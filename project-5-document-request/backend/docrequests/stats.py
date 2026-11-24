from django.db.models import Avg, Count, DurationField, ExpressionWrapper, F
from django.db.models.functions import TruncMonth

from docrequests.models import DocumentRequest


def format_duration(duration):
    if duration is None:
        return "No completed requests yet"
    total_minutes = int(duration.total_seconds() // 60)
    days, minutes = divmod(total_minutes, 60 * 24)
    hours, minutes = divmod(minutes, 60)
    parts = []
    if days:
        parts.append(f"{days} day{'s' if days != 1 else ''}")
    if hours:
        parts.append(f"{hours} hour{'s' if hours != 1 else ''}")
    if minutes or not parts:
        parts.append(f"{minutes} minute{'s' if minutes != 1 else ''}")
    return ", ".join(parts)


def build_request_stats(queryset):
    """Aggregate request volume, status mix, type mix, and turnaround for reports."""
    completed = queryset.filter(status=DocumentRequest.Status.RELEASED)
    average = completed.annotate(
        turnaround=ExpressionWrapper(
            F("release_record__released_at") - F("submitted_at"),
            output_field=DurationField(),
        )
    ).aggregate(average=Avg("turnaround"))["average"]
    counts = {
        status: queryset.filter(status=status).count()
        for status, _label in DocumentRequest.Status.choices
    }
    status_rows = [
        {"code": code, "label": label, "count": counts[code]}
        for code, label in DocumentRequest.Status.choices
    ]
    by_type = list(
        queryset.values("document_type__code", "document_type__name")
        .annotate(total=Count("id"))
        .order_by("-total")
    )
    months = [
        row
        for row in queryset.annotate(month=TruncMonth("submitted_at"))
        .values("month")
        .annotate(total=Count("id"))
        .order_by("month")
        if row["month"]
    ]
    pending = queryset.exclude(
        status__in=[
            DocumentRequest.Status.RELEASED,
            DocumentRequest.Status.REJECTED,
        ]
    ).count()
    return {
        "volume": queryset.count(),
        "pending": pending,
        "completed": counts[DocumentRequest.Status.RELEASED],
        "rejected": counts[DocumentRequest.Status.REJECTED],
        "counts": counts,
        "status_rows": status_rows,
        "type_rows": by_type,
        "turnaround": format_duration(average),
        "turnaround_seconds": int(average.total_seconds()) if average is not None else None,
        "chart": {
            "status_labels": [row["label"] for row in status_rows],
            "status_counts": [row["count"] for row in status_rows],
            "type_labels": [row["document_type__code"] or "Document" for row in by_type],
            "type_counts": [row["total"] for row in by_type],
            "month_labels": [row["month"].strftime("%b %Y") for row in months],
            "month_counts": [row["total"] for row in months],
        },
    }
