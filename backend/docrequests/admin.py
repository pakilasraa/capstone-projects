from django.contrib import admin

from docrequests.models import (
    DocumentRequest,
    ReleaseRecord,
    RequestAttachment,
    WorkflowEvent,
)


class WorkflowEventInline(admin.TabularInline):
    model = WorkflowEvent
    extra = 0
    can_delete = False
    readonly_fields = (
        "actor",
        "action",
        "from_status",
        "to_status",
        "notes",
        "created_at",
    )


@admin.register(DocumentRequest)
class DocumentRequestAdmin(admin.ModelAdmin):
    list_display = (
        "request_number",
        "student",
        "document_type",
        "status",
        "assigned_to",
        "submitted_at",
    )
    list_filter = ("status", "document_type")
    search_fields = ("request_number", "student__username", "purpose")
    readonly_fields = ("request_number", "submitted_at", "updated_at")
    inlines = [WorkflowEventInline]

    def save_model(self, request, obj, form, change):
        is_new = obj.pk is None
        super().save_model(request, obj, form, change)
        if is_new:
            WorkflowEvent.objects.create(
                request=obj,
                actor=request.user,
                action=WorkflowEvent.Action.SUBMITTED,
                from_status="",
                to_status=obj.status,
                notes="Created in the administration site.",
            )


@admin.register(RequestAttachment)
class RequestAttachmentAdmin(admin.ModelAdmin):
    list_display = ("original_name", "request", "uploaded_by", "uploaded_at")


@admin.register(ReleaseRecord)
class ReleaseRecordAdmin(admin.ModelAdmin):
    list_display = ("request", "recipient_name", "delivery_method", "released_at", "released_by")


@admin.register(WorkflowEvent)
class WorkflowEventAdmin(admin.ModelAdmin):
    list_display = ("request", "action", "actor", "from_status", "to_status", "created_at")
    list_filter = ("action",)
