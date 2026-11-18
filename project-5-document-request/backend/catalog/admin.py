from django.contrib import admin

from catalog.models import DocumentRequirement, DocumentType


class DocumentRequirementInline(admin.TabularInline):
    model = DocumentRequirement
    extra = 1


@admin.register(DocumentType)
class DocumentTypeAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "is_active", "updated_at")
    list_filter = ("is_active",)
    search_fields = ("code", "name")
    inlines = [DocumentRequirementInline]


@admin.register(DocumentRequirement)
class DocumentRequirementAdmin(admin.ModelAdmin):
    list_display = ("description", "document_type", "is_mandatory", "sort_order")
    list_filter = ("is_mandatory", "document_type")
