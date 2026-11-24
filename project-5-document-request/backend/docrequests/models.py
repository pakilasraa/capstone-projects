from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models

ALLOWED_ATTACHMENT_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png", ".doc", ".docx"}


def validate_attachment(uploaded_file):
    extension = Path(uploaded_file.name).suffix.lower()
    if extension not in ALLOWED_ATTACHMENT_EXTENSIONS:
        raise ValidationError("Upload a PDF, Word document, or JPEG/PNG image.")
    limit = settings.MAX_UPLOAD_BYTES
    if uploaded_file.size > limit:
        megabytes = limit // (1024 * 1024)
        raise ValidationError(f"File must be {megabytes} MB or smaller.")


class RequestNumberSequence(models.Model):
    """One counter per year so request numbers stay unique under concurrent submits."""

    year = models.PositiveIntegerField(primary_key=True)
    last_number = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.year}: {self.last_number}"


class DocumentRequest(models.Model):
    class Status(models.TextChoices):
        SUBMITTED = "submitted", "Submitted"
        UNDER_VERIFICATION = "under_verification", "Under Verification"
        FOR_PROCESSING = "for_processing", "For Processing"
        READY_FOR_RELEASE = "ready_for_release", "Ready for Release"
        RELEASED = "released", "Released"
        REJECTED = "rejected", "Rejected"

    # Staff cannot skip a step. Rejection is only allowed during verification.
    ALLOWED_TRANSITIONS = {
        Status.SUBMITTED: {Status.UNDER_VERIFICATION},
        Status.UNDER_VERIFICATION: {Status.FOR_PROCESSING, Status.REJECTED},
        Status.FOR_PROCESSING: {Status.READY_FOR_RELEASE},
        Status.READY_FOR_RELEASE: {Status.RELEASED},
        Status.RELEASED: set(),
        Status.REJECTED: set(),
    }

    request_number = models.CharField(max_length=20, unique=True, editable=False)
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="document_requests",
    )
    document_type = models.ForeignKey(
        "catalog.DocumentType",
        on_delete=models.PROTECT,
        related_name="requests",
    )
    copies = models.PositiveSmallIntegerField(default=1, validators=[MinValueValidator(1)])
    purpose = models.TextField()
    status = models.CharField(
        max_length=32,
        choices=Status.choices,
        default=Status.SUBMITTED,
    )
    rejection_reason = models.TextField(blank=True)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_document_requests",
    )
    submitted_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-submitted_at"]
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["student", "status"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(copies__gte=1),
                name="document_request_copies_at_least_one",
            ),
            models.CheckConstraint(
                condition=~models.Q(status="rejected") | ~models.Q(rejection_reason=""),
                name="rejected_document_request_has_reason",
            ),
        ]

    def save(self, *args, **kwargs):
        if not self.request_number:
            from docrequests.numbering import allocate_request_number

            self.request_number = allocate_request_number()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.request_number


class RequestAttachment(models.Model):
    request = models.ForeignKey(
        DocumentRequest,
        on_delete=models.CASCADE,
        related_name="attachments",
    )
    requirement = models.ForeignKey(
        "catalog.DocumentRequirement",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="attachments",
    )
    # Snapshot of the requirement label at upload time for historical display.
    requirement_label = models.CharField(max_length=255, blank=True)
    file = models.FileField(upload_to="request_attachments/%Y/%m/", validators=[validate_attachment])
    original_name = models.CharField(max_length=255)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="uploaded_attachments",
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["request", "requirement"],
                condition=models.Q(requirement__isnull=False),
                name="unique_attachment_per_requirement",
            ),
        ]

    def save(self, *args, **kwargs):
        if self.file and not self.original_name:
            self.original_name = Path(self.file.name).name
        super().save(*args, **kwargs)

    def __str__(self):
        return self.original_name


class WorkflowEvent(models.Model):
    """One auditable action on a request."""

    class Action(models.TextChoices):
        SUBMITTED = "submitted", "Submitted"
        STATUS_CHANGED = "status_changed", "Status changed"
        ASSIGNED = "assigned", "Assigned"
        ATTACHMENT_ADDED = "attachment_added", "Attachment added"
        ATTACHMENT_REPLACED = "attachment_replaced", "Attachment replaced"
        ATTACHMENT_REMOVED = "attachment_removed", "Attachment removed"

    request = models.ForeignKey(
        DocumentRequest,
        on_delete=models.CASCADE,
        related_name="events",
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="document_request_actions",
    )
    action = models.CharField(max_length=32, choices=Action.choices)
    from_status = models.CharField(max_length=32, blank=True)
    to_status = models.CharField(max_length=32, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self):
        return f"{self.request.request_number} {self.action}"


class ReleaseRecord(models.Model):
    """Proof that a finished request was handed to someone."""

    class DeliveryMethod(models.TextChoices):
        PICKUP = "pickup", "Pickup at the records office"
        AUTHORIZED_REPRESENTATIVE = "authorized_representative", "Authorized representative"

    request = models.OneToOneField(
        DocumentRequest,
        on_delete=models.CASCADE,
        related_name="release_record",
    )
    released_at = models.DateTimeField()
    recipient_name = models.CharField(max_length=150)
    delivery_method = models.CharField(max_length=40, choices=DeliveryMethod.choices)
    released_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="releases_recorded",
    )
    instructions = models.TextField(blank=True)
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"Release of {self.request.request_number}"
