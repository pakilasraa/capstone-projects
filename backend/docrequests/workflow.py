from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from docrequests.models import (
    DocumentRequest,
    ReleaseRecord,
    WorkflowEvent,
)
from notifications.models import Notification


def submit_request(*, student, document_type, copies, purpose):
    """Create a submitted request, its first history row, and a confirmation."""
    if not student.is_student:
        raise PermissionDenied("Only a student can submit a document request.")
    if not document_type.is_active:
        raise ValidationError("That document type is not available.")
    if copies < 1:
        raise ValidationError("Enter at least one copy.")
    purpose = purpose.strip()
    if not purpose:
        raise ValidationError("Enter the purpose of the request.")

    with transaction.atomic():
        document_request = DocumentRequest.objects.create(
            student=student,
            document_type=document_type,
            copies=copies,
            purpose=purpose,
            status=DocumentRequest.Status.SUBMITTED,
        )
        WorkflowEvent.objects.create(
            request=document_request,
            actor=student,
            action=WorkflowEvent.Action.SUBMITTED,
            from_status="",
            to_status=DocumentRequest.Status.SUBMITTED,
        )
        Notification.objects.create(
            recipient=student,
            request=document_request,
            kind=Notification.Kind.STATUS_CHANGE,
            title=f"Request {document_request.request_number} was submitted",
            message=(
                f"Your request for {document_type.name} is submitted and waiting "
                "for verification."
            ),
        )
    return document_request


def assign_staff(*, document_request, actor, assignee):
    """Route a request to a records staff member. Only an administrator may do this."""
    if not actor.is_administrator:
        raise PermissionDenied("Only an administrator can assign a request.")
    if document_request.status in {
        DocumentRequest.Status.RELEASED,
        DocumentRequest.Status.REJECTED,
    }:
        raise ValidationError("This request is already finished and cannot be assigned.")
    if not (assignee.is_records_personnel or assignee.is_administrator):
        raise ValidationError("Assign the request to records personnel or an administrator.")

    with transaction.atomic():
        document_request.assigned_to = assignee
        document_request.save(update_fields=["assigned_to", "updated_at"])
        WorkflowEvent.objects.create(
            request=document_request,
            actor=actor,
            action=WorkflowEvent.Action.ASSIGNED,
            from_status=document_request.status,
            to_status=document_request.status,
            notes=f"Assigned to {assignee.username}.",
        )
        Notification.objects.create(
            recipient=assignee,
            request=document_request,
            kind=Notification.Kind.ASSIGNMENT,
            title=f"Request {document_request.request_number} was assigned to you",
            message=f"You can review request {document_request.request_number}.",
        )
    return document_request


def change_status(*, document_request, actor, new_status, notes=""):
    """Move a request one allowed step and store the history and notification."""
    _require_assigned_or_admin(actor, document_request)
    current = document_request.status
    allowed = DocumentRequest.ALLOWED_TRANSITIONS[current]
    if new_status not in allowed:
        current_label = document_request.get_status_display()
        raise ValidationError(
            f"A request that is {current_label} cannot move directly to the selected status."
        )
    notes = notes.strip()
    if new_status == DocumentRequest.Status.REJECTED and not notes:
        raise ValidationError("Enter the reason for rejecting this request.")
    if new_status == DocumentRequest.Status.RELEASED and not _has_release(document_request):
        raise ValidationError("Record the release details before marking the request as released.")

    with transaction.atomic():
        document_request.status = new_status
        if new_status == DocumentRequest.Status.REJECTED:
            document_request.rejection_reason = notes
        document_request.save(update_fields=["status", "rejection_reason", "updated_at"])
        WorkflowEvent.objects.create(
            request=document_request,
            actor=actor,
            action=WorkflowEvent.Action.STATUS_CHANGED,
            from_status=current,
            to_status=new_status,
            notes=notes,
        )
        _notify_student(document_request, notes)
    return document_request


def record_release(*, document_request, actor, recipient_name, delivery_method, instructions=""):
    """Store who received the document, then mark the request released."""
    if document_request.status != DocumentRequest.Status.READY_FOR_RELEASE:
        raise ValidationError("Only a request that is ready for release can be released.")
    recipient_name = recipient_name.strip()
    if not recipient_name:
        raise ValidationError("Enter the name of the person who received the document.")
    if delivery_method not in ReleaseRecord.DeliveryMethod.values:
        raise ValidationError("Choose a valid delivery method.")

    with transaction.atomic():
        ReleaseRecord.objects.create(
            request=document_request,
            released_at=timezone.now(),
            recipient_name=recipient_name,
            delivery_method=delivery_method,
            released_by=actor,
            instructions=instructions.strip(),
        )
        change_status(
            document_request=document_request,
            actor=actor,
            new_status=DocumentRequest.Status.RELEASED,
            notes=f"Released to {recipient_name}.",
        )
    return document_request.release_record


def _require_assigned_or_admin(actor, document_request):
    if not (actor.is_records_personnel or actor.is_administrator):
        raise PermissionDenied("Only records staff or an administrator can update a request.")
    if actor.is_administrator:
        return
    if document_request.assigned_to_id != actor.id:
        raise PermissionDenied("This request is not assigned to you.")


def _has_release(document_request):
    return ReleaseRecord.objects.filter(request=document_request).exists()


def _notify_student(document_request, notes):
    status_label = document_request.get_status_display()
    if document_request.status == DocumentRequest.Status.READY_FOR_RELEASE:
        kind = Notification.Kind.RELEASE_AVAILABLE
        title = f"Request {document_request.request_number} is ready for release"
    else:
        kind = Notification.Kind.STATUS_CHANGE
        title = f"Request {document_request.request_number} is now {status_label}"
    message = f"The status is now {status_label}."
    if notes:
        message = f"{message} {notes}"
    Notification.objects.create(
        recipient=document_request.student,
        request=document_request,
        kind=kind,
        title=title,
        message=message,
    )
