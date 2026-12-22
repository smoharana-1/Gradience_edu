from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def api_root(_request):
    return JsonResponse(
        {
            "service": "Gradient Edu Backend API",
            "status": "running",
            "health_endpoint": "/api/health/",
            "frontend_url": "http://localhost:3000",
        }
    )


urlpatterns = [
    path("", api_root, name="api-root"),
    path("django-admin/", admin.site.urls),
    path("api/", include("accounts.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
