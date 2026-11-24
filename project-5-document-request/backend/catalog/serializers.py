from django.db import transaction
from rest_framework import serializers

from catalog.models import DocumentRequirement, DocumentType


class DocumentRequirementSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentRequirement
        fields = ["id", "description", "is_mandatory", "is_active", "sort_order"]
        read_only_fields = ["id"]


class DocumentTypeSerializer(serializers.ModelSerializer):
    requirements = DocumentRequirementSerializer(many=True, required=False)

    class Meta:
        model = DocumentType
        fields = [
            "id",
            "code",
            "name",
            "description",
            "guidelines",
            "is_active",
            "requirements",
        ]
        read_only_fields = ["id"]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        request = self.context.get("request")
        user = getattr(request, "user", None) if request is not None else None
        if user is None or not getattr(user, "is_administrator", False):
            data["requirements"] = [
                item for item in data.get("requirements", []) if item.get("is_active", True)
            ]
        return data

    def create(self, validated_data):
        requirements = validated_data.pop("requirements", [])
        with transaction.atomic():
            document_type = DocumentType.objects.create(**validated_data)
            for index, item in enumerate(requirements, start=1):
                DocumentRequirement.objects.create(
                    document_type=document_type,
                    sort_order=item.get("sort_order") or index,
                    description=item["description"],
                    is_mandatory=item.get("is_mandatory", True),
                    is_active=item.get("is_active", True),
                )
        return document_type

    def update(self, instance, validated_data):
        # Nested requirement replace is intentionally unsupported so historical
        # attachment links are not mass-deleted. Manage requirements separately.
        validated_data.pop("requirements", None)
        with transaction.atomic():
            for field, value in validated_data.items():
                setattr(instance, field, value)
            instance.save()
        return instance
