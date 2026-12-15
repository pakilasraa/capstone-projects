from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import serializers

from accounts.serializers import UserSerializer
from .models import (
    Accomplishment,
    AttendanceRecord,
    Evaluation,
    Notification,
    Organization,
    OrganizationSite,
    Placement,
    SupervisorAssignment,
)

User = get_user_model()


class OrganizationSiteSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrganizationSite
        fields = ("id", "organization", "name", "address", "city")


class OrganizationSerializer(serializers.ModelSerializer):
    sites = OrganizationSiteSerializer(many=True, read_only=True)

    class Meta:
        model = Organization
        fields = (
            "id",
            "name",
            "address",
            "contact_person",
            "contact_email",
            "contact_phone",
            "website",
            "is_active",
            "created_at",
            "sites",
        )
        read_only_fields = ("created_at",)


class SupervisorAssignmentSerializer(serializers.ModelSerializer):
    supervisor_detail = UserSerializer(source="supervisor", read_only=True)
    organization_name = serializers.CharField(source="organization.name", read_only=True)

    class Meta:
        model = SupervisorAssignment
        fields = (
            "id",
            "organization",
            "organization_name",
            "supervisor",
            "supervisor_detail",
            "site",
            "is_primary",
        )


class PlacementSerializer(serializers.ModelSerializer):
    intern_detail = UserSerializer(source="intern", read_only=True)
    supervisor_detail = UserSerializer(source="supervisor", read_only=True)
    organization_name = serializers.CharField(source="organization.name", read_only=True)
    validated_hours = serializers.DecimalField(max_digits=7, decimal_places=2, read_only=True)
    remaining_hours = serializers.DecimalField(max_digits=7, decimal_places=2, read_only=True)
    progress_percent = serializers.FloatField(read_only=True)

    class Meta:
        model = Placement
        fields = (
            "id",
            "intern",
            "intern_detail",
            "organization",
            "organization_name",
            "site",
            "supervisor",
            "supervisor_detail",
            "required_hours",
            "validated_hours",
            "remaining_hours",
            "progress_percent",
            "start_date",
            "end_date",
            "status",
            "position_title",
            "notes",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("created_at", "updated_at")

    def validate(self, attrs):
        intern = attrs.get("intern") or getattr(self.instance, "intern", None)
        supervisor = attrs.get("supervisor") or getattr(self.instance, "supervisor", None)
        if intern and intern.role != User.Role.INTERN:
            raise serializers.ValidationError({"intern": "Selected user must be an intern."})
        if supervisor and supervisor.role != User.Role.SUPERVISOR:
            raise serializers.ValidationError(
                {"supervisor": "Selected user must be a company supervisor."}
            )
        start = attrs.get("start_date") or getattr(self.instance, "start_date", None)
        end = attrs.get("end_date") or getattr(self.instance, "end_date", None)
        if start and end and end < start:
            raise serializers.ValidationError({"end_date": "End date cannot be before start date."})
        return attrs


class AttendanceRecordSerializer(serializers.ModelSerializer):
    intern_name = serializers.CharField(
        source="placement.intern.get_full_name", read_only=True
    )
    placement_detail = PlacementSerializer(source="placement", read_only=True)

    class Meta:
        model = AttendanceRecord
        fields = (
            "id",
            "placement",
            "placement_detail",
            "intern_name",
            "date",
            "time_in",
            "time_out",
            "hours",
            "latitude",
            "longitude",
            "location_label",
            "notes",
            "status",
            "reviewed_by",
            "review_notes",
            "reviewed_at",
            "created_at",
        )
        read_only_fields = (
            "hours",
            "status",
            "reviewed_by",
            "review_notes",
            "reviewed_at",
            "created_at",
        )


class AttendanceReviewSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=[AttendanceRecord.Status.APPROVED, AttendanceRecord.Status.REJECTED]
    )
    review_notes = serializers.CharField(required=False, allow_blank=True)


ALLOWED_ATTACHMENT_EXTENSIONS = {"pdf", "jpg", "jpeg", "png", "doc", "docx"}
MAX_ATTACHMENT_BYTES = settings.MAX_UPLOAD_BYTES


class AccomplishmentSerializer(serializers.ModelSerializer):
    intern_name = serializers.CharField(
        source="placement.intern.get_full_name", read_only=True
    )

    class Meta:
        model = Accomplishment
        fields = (
            "id",
            "placement",
            "intern_name",
            "date",
            "title",
            "narrative",
            "attachment",
            "status",
            "reviewed_by",
            "review_notes",
            "reviewed_at",
            "created_at",
        )
        read_only_fields = (
            "status",
            "reviewed_by",
            "review_notes",
            "reviewed_at",
            "created_at",
        )

    def validate_attachment(self, value):
        if value is None:
            return value
        name = getattr(value, "name", "") or ""
        extension = name.rsplit(".", 1)[-1].lower() if "." in name else ""
        if extension not in ALLOWED_ATTACHMENT_EXTENSIONS:
            raise serializers.ValidationError(
                "Attachment must be a PDF, JPG, PNG, DOC, or DOCX file."
            )
        size = getattr(value, "size", None)
        if size is not None and size > MAX_ATTACHMENT_BYTES:
            raise serializers.ValidationError("Attachment must be 4 MB or smaller.")
        return value


class AccomplishmentReviewSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=[Accomplishment.Status.APPROVED, Accomplishment.Status.REJECTED]
    )
    review_notes = serializers.CharField(required=False, allow_blank=True)


class EvaluationSerializer(serializers.ModelSerializer):
    placement_detail = PlacementSerializer(source="placement", read_only=True)

    class Meta:
        model = Evaluation
        fields = (
            "id",
            "placement",
            "placement_detail",
            "supervisor",
            "technical_skills",
            "communication",
            "professionalism",
            "teamwork",
            "adaptability",
            "overall_rating",
            "comments",
            "recommendation",
            "submitted_at",
        )
        read_only_fields = ("overall_rating", "submitted_at", "supervisor")

    def validate_scores(self, attrs):
        for field in (
            "technical_skills",
            "communication",
            "professionalism",
            "teamwork",
            "adaptability",
        ):
            value = attrs.get(field)
            if value is not None and not 1 <= value <= 5:
                raise serializers.ValidationError({field: "Rating must be between 1 and 5."})
        return attrs

    def validate(self, attrs):
        return self.validate_scores(attrs)


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ("id", "title", "message", "is_read", "link", "created_at")
        read_only_fields = ("title", "message", "link", "created_at")


class ProgressReportSerializer(serializers.Serializer):
    placement_id = serializers.IntegerField()
    intern = serializers.CharField()
    organization = serializers.CharField()
    required_hours = serializers.DecimalField(max_digits=7, decimal_places=2)
    validated_hours = serializers.DecimalField(max_digits=7, decimal_places=2)
    remaining_hours = serializers.DecimalField(max_digits=7, decimal_places=2)
    progress_percent = serializers.FloatField()
    pending_attendance = serializers.IntegerField()
    pending_accomplishments = serializers.IntegerField()
    status = serializers.CharField()
    has_evaluation = serializers.BooleanField()


class MissingSubmissionSerializer(serializers.Serializer):
    placement_id = serializers.IntegerField()
    intern = serializers.CharField()
    organization = serializers.CharField()
    date = serializers.DateField()
    missing_attendance = serializers.BooleanField()
    missing_accomplishment = serializers.BooleanField()


class AttendanceReportSerializer(serializers.Serializer):
    placement_id = serializers.IntegerField()
    intern = serializers.CharField()
    organization = serializers.CharField()
    total_records = serializers.IntegerField()
    approved = serializers.IntegerField()
    pending = serializers.IntegerField()
    rejected = serializers.IntegerField()
    validated_hours = serializers.DecimalField(max_digits=7, decimal_places=2)
    required_hours = serializers.DecimalField(max_digits=7, decimal_places=2)
    remaining_hours = serializers.DecimalField(max_digits=7, decimal_places=2)
    progress_percent = serializers.FloatField()


class EvaluationReportSerializer(serializers.Serializer):
    placement_id = serializers.IntegerField()
    intern = serializers.CharField()
    organization = serializers.CharField()
    has_evaluation = serializers.BooleanField()
    overall_rating = serializers.DecimalField(
        max_digits=3, decimal_places=2, allow_null=True
    )
    recommendation = serializers.CharField(allow_blank=True)
    submitted_at = serializers.DateTimeField(allow_null=True)
    progress_percent = serializers.FloatField()
    status = serializers.CharField()
