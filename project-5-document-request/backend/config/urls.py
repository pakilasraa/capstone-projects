from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.permissions import AllowAny

from config.views import health

admin.site.site_header = "Document Request Administration"
admin.site.site_title = "Document Request"
admin.site.index_title = "Records office"

urlpatterns = [
    path("", include("office.urls")),
    path("admin/", admin.site.urls),
    path("api/health/", health, name="health"),
    path("api/", include("accounts.urls")),
    path("api/catalog/", include("catalog.urls")),
    path("api/", include("docrequests.urls")),
    path("api/", include("notifications.urls")),
    path(
        "api/schema/",
        SpectacularAPIView.as_view(permission_classes=[AllowAny]),
        name="schema",
    ),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(
            url_name="schema",
            permission_classes=[AllowAny],
        ),
        name="swagger-ui",
    ),
]

if settings.USE_BLOB_STORAGE:
    from config.media_views import serve_media

    urlpatterns += [
        path(f"{settings.MEDIA_URL.strip('/')}/<path:name>", serve_media, name="media"),
    ]
elif settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
