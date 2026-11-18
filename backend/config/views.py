from django.http import JsonResponse


def health(request):
    """Confirms the Django process is running. It does not check PostgreSQL."""
    return JsonResponse(
        {
            "status": "ok",
            "service": "Student Document Request API",
        }
    )
