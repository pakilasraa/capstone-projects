from django.urls import include, path
from rest_framework.routers import DefaultRouter

from catalog.views import DocumentTypeViewSet

router = DefaultRouter()
router.register("document-types", DocumentTypeViewSet, basename="document-type")

urlpatterns = [
    path("", include(router.urls)),
]
