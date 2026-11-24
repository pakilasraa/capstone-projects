from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AccomplishmentViewSet,
    AttendanceReportView,
    AttendanceViewSet,
    DashboardStatsView,
    EvaluationReportView,
    EvaluationViewSet,
    MissingSubmissionsReportView,
    NotificationViewSet,
    OrganizationSiteViewSet,
    OrganizationViewSet,
    PlacementViewSet,
    ProgressReportView,
    SupervisorAssignmentViewSet,
)

router = DefaultRouter()
router.register("organizations", OrganizationViewSet, basename="organization")
router.register("sites", OrganizationSiteViewSet, basename="site")
router.register("supervisor-assignments", SupervisorAssignmentViewSet, basename="supervisor-assignment")
router.register("placements", PlacementViewSet, basename="placement")
router.register("attendance", AttendanceViewSet, basename="attendance")
router.register("accomplishments", AccomplishmentViewSet, basename="accomplishment")
router.register("evaluations", EvaluationViewSet, basename="evaluation")
router.register("notifications", NotificationViewSet, basename="notification")

urlpatterns = [
    path("dashboard/", DashboardStatsView.as_view(), name="api-dashboard"),
    path("reports/progress/", ProgressReportView.as_view(), name="api-progress-report"),
    path(
        "reports/missing-submissions/",
        MissingSubmissionsReportView.as_view(),
        name="api-missing-submissions",
    ),
    path("reports/attendance/", AttendanceReportView.as_view(), name="api-attendance-report"),
    path("reports/evaluations/", EvaluationReportView.as_view(), name="api-evaluation-report"),
    path("", include(router.urls)),
]
