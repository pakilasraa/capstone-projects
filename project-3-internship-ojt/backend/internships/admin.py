from django.contrib import admin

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


class OrganizationSiteInline(admin.TabularInline):
    model = OrganizationSite
    extra = 1


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ("name", "contact_person", "contact_email", "is_active")
    search_fields = ("name", "contact_person", "contact_email")
    list_filter = ("is_active",)
    inlines = [OrganizationSiteInline]


@admin.register(SupervisorAssignment)
class SupervisorAssignmentAdmin(admin.ModelAdmin):
    list_display = ("organization", "supervisor", "site", "is_primary")
    list_filter = ("organization",)


@admin.register(Placement)
class PlacementAdmin(admin.ModelAdmin):
    list_display = (
        "intern",
        "organization",
        "supervisor",
        "required_hours",
        "status",
        "start_date",
    )
    list_filter = ("status", "organization")
    search_fields = ("intern__username", "intern__first_name", "organization__name")


@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(admin.ModelAdmin):
    list_display = ("placement", "date", "time_in", "time_out", "hours", "status")
    list_filter = ("status", "date")


@admin.register(Accomplishment)
class AccomplishmentAdmin(admin.ModelAdmin):
    list_display = ("title", "placement", "date", "status")
    list_filter = ("status",)


@admin.register(Evaluation)
class EvaluationAdmin(admin.ModelAdmin):
    list_display = ("placement", "supervisor", "overall_rating", "submitted_at")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("user", "title", "is_read", "created_at")
    list_filter = ("is_read",)
