from django.db import models


class DocumentType(models.Model):
    """An academic document a student can request, such as a transcript.

    This catalog describes the request. It does not store the official record.
    """

    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    guidelines = models.TextField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def save(self, *args, **kwargs):
        self.code = self.code.strip().upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.code} — {self.name}"


class DocumentRequirement(models.Model):
    """One requirement the student must satisfy for a document type.

    Prefer deactivating requirements that already appear on submitted requests
    instead of deleting them, so historical attachments keep their link.
    """

    document_type = models.ForeignKey(
        DocumentType,
        on_delete=models.CASCADE,
        related_name="requirements",
    )
    description = models.CharField(max_length=255)
    is_mandatory = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "id"]

    def __str__(self):
        return self.description
