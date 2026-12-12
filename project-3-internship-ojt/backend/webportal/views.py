from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_date

from internships.models import (
    Accomplishment,
    AttendanceRecord,
    Evaluation,
    Organization,
    OrganizationSite,
    Placement,
)
from internships.services import mark_reviewed, missing_submission_gaps, notify

User = get_user_model()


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
    if request.method == "POST":
        action = request.POST.get("action", "create_org")
        if action == "add_site":
            org = get_object_or_404(Organization, pk=request.POST.get("organization_id"))
            site_name = request.POST.get("site_name", "").strip()
            if not site_name:
                messages.error(request, "Enter the site name.")
            else:
                OrganizationSite.objects.create(
                    organization=org,
                    name=site_name,
                    address=request.POST.get("site_address", "").strip(),
                    city=request.POST.get("site_city", "").strip(),
                )
                messages.success(request, f"Site {site_name} was added to {org.name}.")
            return redirect("organizations")

        if action == "update_org":
            org = get_object_or_404(Organization, pk=request.POST.get("organization_id"))
            name = request.POST.get("name", "").strip()
            if not name:
                messages.error(request, "Enter the organization name.")
                return redirect("organizations")
            org.name = name
            org.address = request.POST.get("address", "").strip()
            org.contact_person = request.POST.get("contact_person", "").strip()
            org.contact_email = request.POST.get("contact_email", "").strip()
            org.contact_phone = request.POST.get("contact_phone", "").strip()
            org.save()
            messages.success(request, f"Organization {name} was updated.")
            return redirect("organizations")

        name = request.POST.get("name", "").strip()
        if not name:
            messages.error(request, "Enter the organization name.")
        else:
            Organization.objects.create(
                name=name,
                address=request.POST.get("address", "").strip(),
                contact_person=request.POST.get("contact_person", "").strip(),
                contact_email=request.POST.get("contact_email", "").strip(),
                contact_phone=request.POST.get("contact_phone", "").strip(),
            )
            messages.success(request, f"Organization {name} was saved.")
            return redirect("organizations")
    orgs = Organization.objects.prefetch_related("sites").all()
    return render(request, "webportal/organizations.html", {"organizations": orgs})


@login_required
def placements(request):
    if request.method == "POST" and request.user.is_coordinator:
        try:
            intern = User.objects.get(pk=request.POST.get("intern"), role=User.Role.INTERN)
            organization = Organization.objects.get(pk=request.POST.get("organization"))
            supervisor = User.objects.get(
                pk=request.POST.get("supervisor"),
                role=User.Role.SUPERVISOR,
            )
            start_date = parse_date(request.POST.get("start_date", ""))
            required_hours = Decimal(request.POST.get("required_hours") or "486")
            if start_date is None:
                raise ValueError("start date")
            position_title = request.POST.get("position_title", "").strip()
            placement_id = request.POST.get("placement_id", "").strip()
            if placement_id:
                placement = get_object_or_404(Placement, pk=placement_id)
                placement.intern = intern
                placement.organization = organization
                placement.supervisor = supervisor
                placement.required_hours = required_hours
                placement.start_date = start_date
                placement.position_title = position_title
                status = request.POST.get("status", "")
                if status in Placement.Status.values:
                    placement.status = status
                placement.save()
                messages.success(request, "Placement was updated.")
            else:
                Placement.objects.create(
                    intern=intern,
                    organization=organization,
                    supervisor=supervisor,
                    required_hours=required_hours,
                    start_date=start_date,
                    position_title=position_title,
                    status=Placement.Status.ACTIVE,
                )
                messages.success(request, "Placement was created.")
            return redirect("placements")
        except (User.DoesNotExist, Organization.DoesNotExist, InvalidOperation, ValueError):
            messages.error(request, "Check the placement fields and try again.")

    qs = Placement.objects.select_related("intern", "organization", "supervisor")
    if request.user.is_supervisor:
        qs = qs.filter(supervisor=request.user)
    elif request.user.is_intern:
        qs = qs.filter(intern=request.user)
    context = {
        "placements": qs,
        "interns": User.objects.filter(role=User.Role.INTERN, is_active=True),
        "organizations": Organization.objects.filter(is_active=True),
        "supervisors": User.objects.filter(role=User.Role.SUPERVISOR, is_active=True),
    }
    return render(request, "webportal/placements.html", context)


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
def users(request):
    if request.method == "POST":
        action = request.POST.get("action", "create_user")
        if action == "toggle_active":
            account = get_object_or_404(User, pk=request.POST.get("user_id"))
            if account.id == request.user.id or account.is_coordinator:
                messages.error(request, "That account cannot be changed here.")
            else:
                account.is_active = not account.is_active
                account.save(update_fields=["is_active"])
                state = "activated" if account.is_active else "deactivated"
                messages.success(request, f"{account.username} was {state}.")
            return redirect("users")

        role = request.POST.get("role", "").strip()
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "").strip()
        first_name = request.POST.get("first_name", "").strip()
        last_name = request.POST.get("last_name", "").strip()
        email = request.POST.get("email", "").strip()
        phone = request.POST.get("phone", "").strip()
        student_id = request.POST.get("student_id", "").strip()
        course = request.POST.get("course", "").strip()
        year_level = request.POST.get("year_level", "").strip()

        if role not in {User.Role.INTERN, User.Role.SUPERVISOR}:
            messages.error(request, "Choose intern or supervisor.")
        elif not username or not password:
            messages.error(request, "Username and password are required.")
        elif len(password) < 8:
            messages.error(request, "Use a password with at least 8 characters.")
        elif User.objects.filter(username__iexact=username).exists():
            messages.error(request, "That username is already taken.")
        else:
            User.objects.create_user(
                username=username,
                password=password,
                role=role,
                first_name=first_name,
                last_name=last_name,
                email=email,
                phone=phone,
                student_id=student_id if role == User.Role.INTERN else "",
                course=course if role == User.Role.INTERN else "",
                year_level=year_level if role == User.Role.INTERN else "",
            )
            messages.success(
                request,
                f"{role.title()} account “{username}” was created. Share the login details securely.",
            )
            return redirect("users")

    accounts = User.objects.filter(
        role__in=[User.Role.INTERN, User.Role.SUPERVISOR]
    ).order_by("role", "username")
    role_filter = request.GET.get("role", "").strip()
    if role_filter in {User.Role.INTERN, User.Role.SUPERVISOR}:
        accounts = accounts.filter(role=role_filter)

    return render(
        request,
        "webportal/users.html",
        {
            "accounts": accounts,
            "role_filter": role_filter,
            "intern_count": User.objects.filter(role=User.Role.INTERN).count(),
            "supervisor_count": User.objects.filter(role=User.Role.SUPERVISOR).count(),
        },
    )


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
                "pending_attendance": p.attendance_records.filter(
                    status=AttendanceRecord.Status.PENDING
                ).count(),
                "pending_accomplishments": p.accomplishments.filter(
                    status=Accomplishment.Status.PENDING
                ).count(),
                "has_eval": hasattr(p, "evaluation"),
            }
        )
    active = placements.filter(status=Placement.Status.ACTIVE)
    gaps = missing_submission_gaps(active)[:100]
    return render(
        request,
        "webportal/reports.html",
        {
            "rows": rows,
            "gaps": gaps,
            "eval_count": sum(1 for row in rows if row["has_eval"]),
            "generated_at": timezone.now(),
        },
    )
