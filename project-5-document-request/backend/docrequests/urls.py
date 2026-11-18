from django.urls import include, path
from rest_framework.routers import DefaultRouter

from docrequests.views import DocumentRequestViewSet

router = DefaultRouter()
router.register("requests", DocumentRequestViewSet, basename="document-request")

urlpatterns = [
    path("", include(router.urls)),
]
