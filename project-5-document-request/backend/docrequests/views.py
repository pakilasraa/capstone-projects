from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.permissions import IsAdministrator, IsRecordsStaff, IsStudent
from docrequests.models import DocumentRequest, RequestAttachment
from docrequests.serializers import (
    AssignStaffSerializer,
    AttachmentUploadSerializer,
    DocumentRequestCreateSerializer,
    DocumentRequestDetailSerializer,
    DocumentRequestListSerializer,
    ReleaseSerializer,
    RequestAttachmentSerializer,
    StatusChangeSerializer,
)
from docrequests.workflow import (
    add_attachment,
    assign_staff,
    change_status,
    record_release,
    remove_attachment,
    replace_attachment,
    submit_request,
)


class DocumentRequestViewSet(viewsets.ModelViewSet):
    """Students submit and follow their own requests.

    Records personnel see requests assigned to them and move those requests
    one allowed step at a time. Administrators see every request, assign staff,
    and may also move the status.
    """

    http_method_names = ["get", "post", "head", "options"]
    parser_classes = [JSONParser, FormParser, MultiPartParser]
    filterset_fields = ["status", "document_type"]
    search_fields = ["request_number", "purpose"]
    ordering_fields = ["submitted_at", "updated_at"]

    def get_queryset(self):
        queryset = DocumentRequest.objects.select_related(
            "document_type",
            "student",
            "assigned_to",
            "release_record",
        ).prefetch_related(
            "attachments",
            "attachments__requirement",
            "events",
            "document_type__requirements",
        )
        user = self.request.user
        if user.is_administrator:
            return queryset
        if user.is_records_personnel:
            return queryset.filter(assigned_to=user)
        if user.is_student:
            return queryset.filter(student=user)
        return queryset.none()

    def get_serializer_class(self):
        if self.action == "create":
            return DocumentRequestCreateSerializer
        if self.action == "list":
            return DocumentRequestListSerializer
        return DocumentRequestDetailSerializer

    def get_permissions(self):
        if self.action in {"create", "attachments", "replace_attachment", "remove_attachment"}:
            return [IsStudent()]
        if self.action == "assign":
            return [IsAdministrator()]
        if self.action in {"transition", "release"}:
            return [IsRecordsStaff()]
        return [IsAuthenticated()]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        document_request = _run_workflow(
            lambda: submit_request(student=request.user, **serializer.validated_data)
        )
        return self._detail_response(document_request, status_code=201)

    @action(
        detail=True,
        methods=["post"],
        parser_classes=[MultiPartParser, FormParser],
        url_path="attachments",
    )
    def attachments(self, request, pk=None):
        document_request = self.get_object()
        serializer = AttachmentUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        attachment = _run_workflow(
            lambda: add_attachment(
                document_request=document_request,
                student=request.user,
                uploaded_file=serializer.validated_data["file"],
                requirement=serializer.validated_data.get("requirement"),
            )
        )
        return Response(
            RequestAttachmentSerializer(attachment, context=self.get_serializer_context()).data,
            status=201,
        )

    @action(
        detail=True,
        methods=["post"],
        parser_classes=[MultiPartParser, FormParser],
        url_path=r"attachments/(?P<attachment_id>[0-9]+)/replace",
    )
    def replace_attachment(self, request, pk=None, attachment_id=None):
        document_request = self.get_object()
        attachment = _get_attachment(document_request, attachment_id)
        serializer = AttachmentUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = _run_workflow(
            lambda: replace_attachment(
                document_request=document_request,
                student=request.user,
                attachment=attachment,
                uploaded_file=serializer.validated_data["file"],
            )
        )
        return Response(
            RequestAttachmentSerializer(updated, context=self.get_serializer_context()).data
        )

    @action(
        detail=True,
        methods=["post"],
        url_path=r"attachments/(?P<attachment_id>[0-9]+)/remove",
    )
    def remove_attachment(self, request, pk=None, attachment_id=None):
        document_request = self.get_object()
        attachment = _get_attachment(document_request, attachment_id)
        _run_workflow(
            lambda: remove_attachment(
                document_request=document_request,
                student=request.user,
                attachment=attachment,
            )
        )
        return Response(status=204)

    @action(detail=True, methods=["post"])
    def assign(self, request, pk=None):
        document_request = self.get_object()
        serializer = AssignStaffSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        document_request = _run_workflow(
            lambda: assign_staff(
                document_request=document_request,
                actor=request.user,
                assignee=serializer.validated_data["assignee"],
            )
        )
        return self._detail_response(document_request)

    @action(detail=True, methods=["post"], url_path="status")
    def transition(self, request, pk=None):
        document_request = self.get_object()
        serializer = StatusChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        document_request = _run_workflow(
            lambda: change_status(
                document_request=document_request,
                actor=request.user,
                new_status=serializer.validated_data["status"],
                notes=serializer.validated_data["notes"],
            )
        )
        return self._detail_response(document_request)

    @action(detail=True, methods=["post"])
    def release(self, request, pk=None):
        document_request = self.get_object()
        serializer = ReleaseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        _run_workflow(
            lambda: record_release(
                document_request=document_request,
                actor=request.user,
                recipient_name=serializer.validated_data["recipient_name"],
                delivery_method=serializer.validated_data["delivery_method"],
                instructions=serializer.validated_data["instructions"],
            )
        )
        document_request.refresh_from_db()
        return self._detail_response(document_request)

    def _detail_response(self, document_request, status_code=200):
        document_request.refresh_from_db()
        prefetched = getattr(document_request, "_prefetched_objects_cache", None)
        if prefetched is not None:
            prefetched.clear()
        output = DocumentRequestDetailSerializer(
            document_request,
            context=self.get_serializer_context(),
        )
        return Response(output.data, status=status_code)


def _get_attachment(document_request, attachment_id):
    try:
        return document_request.attachments.get(pk=attachment_id)
    except RequestAttachment.DoesNotExist as exc:
        raise ValidationError("That attachment was not found on this request.") from exc


def _run_workflow(operation):
    try:
        return operation()
    except DjangoPermissionDenied as exc:
        raise PermissionDenied(str(exc)) from exc
    except DjangoValidationError as exc:
        raise ValidationError(exc.messages) from exc
