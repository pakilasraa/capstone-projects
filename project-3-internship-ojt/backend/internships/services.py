from datetime import timedelta

from django.utils import timezone

from .models import AttendanceRecord, Notification, Placement


def notify(user, title, message, link=""):
    return Notification.objects.create(
        user=user,
        title=title,
        message=message,
        link=link,
    )


def mark_reviewed(instance, reviewer, status, notes=""):
    instance.status = status
    instance.reviewed_by = reviewer
    instance.review_notes = notes
    instance.reviewed_at = timezone.now()
    instance.save()
    return instance


def missing_submission_gaps(placements, *, start=None, end=None):
    """
    Weekday dates inside each placement window with no attendance and/or
    no accomplishment submission (true gaps, not pending reviews).
    """
    today = timezone.localdate()
    gaps = []
    for placement in placements:
        window_start = start or placement.start_date
        window_end = end or placement.end_date or today
        if window_start is None:
            continue
        if window_end > today:
            window_end = today
        if window_end < window_start:
            continue

        attendance_dates = set(
            placement.attendance_records.filter(
                date__gte=window_start,
                date__lte=window_end,
            ).values_list("date", flat=True)
        )
        accomplishment_dates = set(
            placement.accomplishments.filter(
                date__gte=window_start,
                date__lte=window_end,
            ).values_list("date", flat=True)
        )

        day = window_start
        while day <= window_end:
            if day.weekday() < 5:  # Mon–Fri
                missing_attendance = day not in attendance_dates
                missing_accomplishment = day not in accomplishment_dates
                if missing_attendance or missing_accomplishment:
                    gaps.append(
                        {
                            "placement_id": placement.id,
                            "intern": placement.intern.get_full_name()
                            or placement.intern.username,
                            "organization": placement.organization.name,
                            "date": day,
                            "missing_attendance": missing_attendance,
                            "missing_accomplishment": missing_accomplishment,
                        }
                    )
            day += timedelta(days=1)
    return gaps


def attendance_summary(placements):
    rows = []
    for placement in placements:
        records = placement.attendance_records.all()
        rows.append(
            {
                "placement_id": placement.id,
                "intern": placement.intern.get_full_name() or placement.intern.username,
                "organization": placement.organization.name,
                "total_records": records.count(),
                "approved": records.filter(status=AttendanceRecord.Status.APPROVED).count(),
                "pending": records.filter(status=AttendanceRecord.Status.PENDING).count(),
                "rejected": records.filter(status=AttendanceRecord.Status.REJECTED).count(),
                "validated_hours": placement.validated_hours,
                "required_hours": placement.required_hours,
                "remaining_hours": placement.remaining_hours,
                "progress_percent": placement.progress_percent,
            }
        )
    return rows


def evaluation_summary(placements):
    rows = []
    for placement in placements.select_related("evaluation", "intern", "organization"):
        evaluation = getattr(placement, "evaluation", None)
        rows.append(
            {
                "placement_id": placement.id,
                "intern": placement.intern.get_full_name() or placement.intern.username,
                "organization": placement.organization.name,
                "has_evaluation": evaluation is not None,
                "overall_rating": evaluation.overall_rating if evaluation else None,
                "recommendation": evaluation.recommendation if evaluation else "",
                "submitted_at": evaluation.submitted_at if evaluation else None,
                "progress_percent": placement.progress_percent,
                "status": placement.status,
            }
        )
    return rows


def active_placements_queryset():
    return Placement.objects.filter(status=Placement.Status.ACTIVE).select_related(
        "intern", "organization"
    )