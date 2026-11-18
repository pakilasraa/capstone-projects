from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from accounts.permissions import IsAdministrator
from catalog.models import DocumentType
from catalog.serializers import DocumentTypeSerializer


class DocumentTypeViewSet(viewsets.ModelViewSet):
    """Document types, requirements, and guidelines.

    Students and records staff can read active types. Administrators can also
    create and edit the catalog. Deleting a type is left to the database rules
    so a type that already has requests cannot disappear by accident.
    """

    serializer_class = DocumentTypeSerializer
    http_method_names = ["get", "post", "patch", "head", "options"]
    search_fields = ["code", "name"]
    ordering_fields = ["name", "code"]

    def get_queryset(self):
        queryset = DocumentType.objects.prefetch_related("requirements")
        if self.request.user.is_administrator:
            return queryset
        return queryset.filter(is_active=True)

    def get_permissions(self):
        if self.action in {"create", "partial_update", "update"}:
            return [IsAdministrator()]
        return [IsAuthenticated()]
