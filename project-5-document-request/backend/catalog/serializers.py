from django.db import transaction
from rest_framework import serializers

from catalog.models import DocumentRequirement, DocumentType


class DocumentRequirementSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentRequirement
        fields = ["id", "description", "is_mandatory", "sort_order"]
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

    def create(self, validated_data):
        requirements = validated_data.pop("requirements", [])
        with transaction.atomic():
            document_type = DocumentType.objects.create(**validated_data)
            for item in requirements:
                DocumentRequirement.objects.create(document_type=document_type, **item)
        return document_type

    def update(self, instance, validated_data):
        requirements = validated_data.pop("requirements", None)
        with transaction.atomic():
            for field, value in validated_data.items():
                setattr(instance, field, value)
            instance.save()
            if requirements is not None:
                instance.requirements.all().delete()
                for item in requirements:
                    DocumentRequirement.objects.create(document_type=instance, **item)
        return instance
