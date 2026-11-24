from django.urls import include, path
from rest_framework.routers import DefaultRouter

from docrequests.report_views import RequestReportView
from docrequests.views import DocumentRequestViewSet

router = DefaultRouter()
router.register("requests", DocumentRequestViewSet, basename="document-request")

urlpatterns = [
    path("reports/requests/", RequestReportView.as_view(), name="request-reports"),
    path("", include(router.urls)),
]
