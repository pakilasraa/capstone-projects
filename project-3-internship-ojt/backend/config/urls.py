from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
    path("api/", include("accounts.urls")),
    path("api/", include("internships.urls")),
    path("", include("webportal.urls")),
]

if settings.USE_BLOB_STORAGE:
    from config.media_views import serve_media

    urlpatterns += [
        path(f"{settings.MEDIA_URL.strip('/')}/<path:name>", serve_media, name="media"),
    ]
elif settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
