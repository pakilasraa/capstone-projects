from rest_framework import serializers

from accounts.models import User
from catalog.models import DocumentRequirement, DocumentType
from catalog.serializers import DocumentTypeSerializer
from docrequests.models import DocumentRequest, ReleaseRecord, RequestAttachment, WorkflowEvent
from docrequests.workflow import student_can_edit_attachments


class RequestAttachmentSerializer(serializers.ModelSerializer):
    requirement_id = serializers.IntegerField(source="requirement.id", read_only=True, allow_null=True)
    requirement_description = serializers.SerializerMethodField()

    class Meta:
        model = RequestAttachment
        fields = [
            "id",
            "file",
            "original_name",
            "uploaded_at",
            "requirement_id",
            "requirement_description",
        ]
        read_only_fields = [
            "id",
            "original_name",
            "uploaded_at",
            "requirement_id",
            "requirement_description",
        ]

    def get_requirement_description(self, attachment):
        if attachment.requirement_label:
            return attachment.requirement_label
        if attachment.requirement_id:
            return attachment.requirement.description
        return None


class WorkflowEventSerializer(serializers.ModelSerializer):
    actor_username = serializers.CharField(source="actor.username", read_only=True)

    class Meta:
        model = WorkflowEvent
        fields = [
            "id",
            "action",
            "from_status",
            "to_status",
            "notes",
            "actor_username",
            "created_at",
        ]


class DocumentRequestCreateSerializer(serializers.Serializer):
    document_type = serializers.PrimaryKeyRelatedField(
        queryset=DocumentType.objects.filter(is_active=True)
    )
    copies = serializers.IntegerField(min_value=1)
    purpose = serializers.CharField()


class DocumentRequestListSerializer(serializers.ModelSerializer):
    document_type_code = serializers.CharField(source="document_type.code", read_only=True)
    document_type_name = serializers.CharField(source="document_type.name", read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    student_username = serializers.CharField(source="student.username", read_only=True)

    class Meta:
        model = DocumentRequest
        fields = [
            "id",
            "request_number",
            "document_type",
            "document_type_code",
            "document_type_name",
            "copies",
            "purpose",
            "status",
            "status_label",
            "student_username",
            "submitted_at",
            "updated_at",
        ]


class ReleaseRecordSerializer(serializers.ModelSerializer):
    delivery_method_label = serializers.CharField(
        source="get_delivery_method_display",
        read_only=True,
    )

    class Meta:
        model = ReleaseRecord
        fields = [
            "released_at",
            "recipient_name",
            "delivery_method",
            "delivery_method_label",
            "instructions",
            "notes",
        ]


class DocumentRequestDetailSerializer(DocumentRequestListSerializer):
    document_type_detail = DocumentTypeSerializer(source="document_type", read_only=True)
    attachments = RequestAttachmentSerializer(many=True, read_only=True)
    events = WorkflowEventSerializer(many=True, read_only=True)
    rejection_reason = serializers.CharField(read_only=True)
    assigned_to_username = serializers.CharField(
        source="assigned_to.username",
        read_only=True,
        allow_null=True,
    )
    release = serializers.SerializerMethodField()
    can_edit_attachments = serializers.SerializerMethodField()

    class Meta(DocumentRequestListSerializer.Meta):
        fields = DocumentRequestListSerializer.Meta.fields + [
            "document_type_detail",
            "attachments",
            "events",
            "rejection_reason",
            "assigned_to_username",
            "release",
            "can_edit_attachments",
        ]

    def get_release(self, document_request):
        record = getattr(document_request, "release_record", None)
        if record is None:
            return None
        return ReleaseRecordSerializer(record).data

    def get_can_edit_attachments(self, document_request):
        return student_can_edit_attachments(document_request)


class AttachmentUploadSerializer(serializers.Serializer):
    file = serializers.FileField()
    requirement = serializers.PrimaryKeyRelatedField(
        queryset=DocumentRequirement.objects.all(),
        required=False,
        allow_null=True,
    )


class AssignStaffSerializer(serializers.Serializer):
    assignee = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(
            role__in=[User.Role.RECORDS_PERSONNEL, User.Role.ADMINISTRATOR],
            is_active=True,
        )
    )


class StatusChangeSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=DocumentRequest.Status.choices)
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class ReleaseSerializer(serializers.Serializer):
    recipient_name = serializers.CharField(max_length=150)
    delivery_method = serializers.ChoiceField(choices=ReleaseRecord.DeliveryMethod.choices)
    instructions = serializers.CharField(required=False, allow_blank=True, default="")
