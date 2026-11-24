from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsRecordsStaff
from docrequests.models import DocumentRequest
from docrequests.stats import build_request_stats


class RequestReportView(APIView):
    """Processing volume, queues, completion, and turnaround for records staff."""

    permission_classes = [IsAuthenticated, IsRecordsStaff]

    def get(self, request):
        queryset = DocumentRequest.objects.select_related(
            "document_type",
            "release_record",
        )
        if not request.user.is_administrator:
            queryset = queryset.filter(assigned_to=request.user)
        stats = build_request_stats(queryset)
        pending_queue = list(
            queryset.filter(status=DocumentRequest.Status.UNDER_VERIFICATION)
            .order_by("submitted_at")
            .values(
                "id",
                "request_number",
                "status",
                "submitted_at",
                "document_type__code",
                "document_type__name",
            )[:20]
        )
        return Response(
            {
                "scope": "all" if request.user.is_administrator else "assigned",
                "volume": stats["volume"],
                "pending": stats["pending"],
                "completed": stats["completed"],
                "rejected": stats["rejected"],
                "counts": stats["counts"],
                "status_rows": stats["status_rows"],
                "type_rows": stats["type_rows"],
                "turnaround": stats["turnaround"],
                "turnaround_seconds": stats["turnaround_seconds"],
                "chart": stats["chart"],
                "pending_verification_queue": pending_queue,
            }
        )
