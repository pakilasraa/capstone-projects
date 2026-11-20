from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from internships.models import (
    Accomplishment,
    AttendanceRecord,
    Evaluation,
    Organization,
    Placement,
)
from internships.services import mark_reviewed, notify


def coordinator_required(user):
    return user.is_authenticated and user.is_coordinator


@login_required
def dashboard(request):
    placements = Placement.objects.select_related("intern", "organization", "supervisor")
    if request.user.is_supervisor:
        placements = placements.filter(supervisor=request.user)
    elif request.user.is_intern:
        placements = placements.filter(intern=request.user)

    context = {
        "placement_count": placements.count(),
        "active_count": placements.filter(status=Placement.Status.ACTIVE).count(),
        "org_count": Organization.objects.filter(is_active=True).count(),
        "pending_attendance": AttendanceRecord.objects.filter(
            placement__in=placements, status=AttendanceRecord.Status.PENDING
        ).count(),
        "pending_accomplishments": Accomplishment.objects.filter(
            placement__in=placements, status=Accomplishment.Status.PENDING
        ).count(),
        "evaluations": Evaluation.objects.filter(placement__in=placements).count(),
        "progress_rows": placements.annotate(
            pending_att=Count(
                "attendance_records",
                filter=Q(attendance_records__status=AttendanceRecord.Status.PENDING),
            )
        )[:20],
    }
    return render(request, "webportal/dashboard.html", context)


@login_required
@user_passes_test(coordinator_required)
def organizations(request):
    orgs = Organization.objects.prefetch_related("sites").all()
    return render(request, "webportal/organizations.html", {"organizations": orgs})


@login_required
def placements(request):
    qs = Placement.objects.select_related("intern", "organization", "supervisor")
    if request.user.is_supervisor:
        qs = qs.filter(supervisor=request.user)
    elif request.user.is_intern:
        qs = qs.filter(intern=request.user)
    return render(request, "webportal/placements.html", {"placements": qs})


@login_required
def placement_detail(request, pk):
    placement = get_object_or_404(
        Placement.objects.select_related("intern", "organization", "supervisor"),
        pk=pk,
    )
    if request.user.is_intern and placement.intern_id != request.user.id:
        return redirect("dashboard")
    if request.user.is_supervisor and placement.supervisor_id != request.user.id:
        return redirect("dashboard")
    attendance = placement.attendance_records.all()[:30]
    accomplishments = placement.accomplishments.all()[:30]
    evaluation = getattr(placement, "evaluation", None)
    return render(
        request,
        "webportal/placement_detail.html",
        {
            "placement": placement,
            "attendance": attendance,
            "accomplishments": accomplishments,
            "evaluation": evaluation,
        },
    )


@login_required
def attendance_queue(request):
    qs = AttendanceRecord.objects.select_related(
        "placement__intern", "placement__organization"
    ).filter(status=AttendanceRecord.Status.PENDING)
    if request.user.is_supervisor:
        qs = qs.filter(placement__supervisor=request.user)
    elif not request.user.is_coordinator:
        qs = qs.filter(placement__intern=request.user)
    return render(request, "webportal/attendance_queue.html", {"records": qs})


@login_required
def review_attendance(request, pk):
    record = get_object_or_404(AttendanceRecord, pk=pk)
    if not (
        request.user.is_coordinator or record.placement.supervisor_id == request.user.id
    ):
        return redirect("attendance_queue")
    if request.method == "POST":
        decision = request.POST.get("status")
        notes = request.POST.get("review_notes", "")
        if decision in {AttendanceRecord.Status.APPROVED, AttendanceRecord.Status.REJECTED}:
            mark_reviewed(record, request.user, decision, notes)
            notify(
                record.placement.intern,
                "Attendance reviewed",
                f"Your attendance for {record.date} was {decision}.",
            )
        return redirect("attendance_queue")
    return render(request, "webportal/review_attendance.html", {"record": record})


@login_required
def accomplishments_queue(request):
    qs = Accomplishment.objects.select_related(
        "placement__intern", "placement__organization"
    ).filter(status=Accomplishment.Status.PENDING)
    if request.user.is_supervisor:
        qs = qs.filter(placement__supervisor=request.user)
    elif not request.user.is_coordinator:
        qs = qs.filter(placement__intern=request.user)
    return render(request, "webportal/accomplishments_queue.html", {"items": qs})


@login_required
def review_accomplishment(request, pk):
    item = get_object_or_404(Accomplishment, pk=pk)
    if not (
        request.user.is_coordinator or item.placement.supervisor_id == request.user.id
    ):
        return redirect("accomplishments_queue")
    if request.method == "POST":
        decision = request.POST.get("status")
        notes = request.POST.get("review_notes", "")
        if decision in {Accomplishment.Status.APPROVED, Accomplishment.Status.REJECTED}:
            mark_reviewed(item, request.user, decision, notes)
            notify(
                item.placement.intern,
                "Accomplishment reviewed",
                f'"{item.title}" was {decision}.',
            )
        return redirect("accomplishments_queue")
    return render(request, "webportal/review_accomplishment.html", {"item": item})


@login_required
@user_passes_test(coordinator_required)
def reports(request):
    placements = Placement.objects.select_related("intern", "organization")
    rows = []
    for p in placements:
        rows.append(
            {
                "placement": p,
                "validated": p.validated_hours,
                "remaining": p.remaining_hours,
                "progress": p.progress_percent,
                "missing_attendance": p.attendance_records.filter(
                    status=AttendanceRecord.Status.PENDING
                ).count(),
                "has_eval": hasattr(p, "evaluation"),
            }
        )
    return render(
        request,
        "webportal/reports.html",
        {"rows": rows, "generated_at": timezone.now()},
    )
