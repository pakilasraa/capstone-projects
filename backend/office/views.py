from functools import wraps

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Avg, Count, DurationField, ExpressionWrapper, F, Q
from django.db.models.functions import TruncMonth
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from accounts.models import User
from catalog.models import DocumentRequirement, DocumentType
from docrequests.models import DocumentRequest
from docrequests.workflow import assign_staff, change_status, record_release
from office.forms import (
    AssignForm,
    DocumentTypeForm,
    OfficeAuthenticationForm,
    RejectForm,
    ReleaseForm,
    RequirementForm,
    StaffCreateForm,
    StaffEditForm,
)

NEXT_STATUS_LABELS = {
    DocumentRequest.Status.UNDER_VERIFICATION: "Start verification",
    DocumentRequest.Status.FOR_PROCESSING: "Accept and send to processing",
    DocumentRequest.Status.READY_FOR_RELEASE: "Mark ready for release",
}


def office_required(view):
    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        user = request.user
        if not (user.is_records_personnel or user.is_administrator):
            logout(request)
            messages.error(
                request,
                "Students sign in through the mobile app. This website is for the records office.",
            )
            return redirect("office:login")
        return view(request, *args, **kwargs)

    return wrapper


def administrator_required(view):
    @office_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_administrator:
            messages.error(request, "Only an administrator can open that page.")
            return redirect("office:dashboard")
        return view(request, *args, **kwargs)

    return wrapper


def visible_requests(user):
    queryset = DocumentRequest.objects.select_related(
        "student",
        "student__student_profile",
        "document_type",
        "assigned_to",
        "release_record",
    )
    if user.is_administrator:
        return queryset
    return queryset.filter(assigned_to=user)


def _format_duration(duration):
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


def _dashboard_numbers(queryset):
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
    return {
        "volume": queryset.count(),
        "pending": queryset.exclude(
            status__in=[
                DocumentRequest.Status.RELEASED,
                DocumentRequest.Status.REJECTED,
            ]
        ).count(),
        "completed": counts[DocumentRequest.Status.RELEASED],
        "rejected": counts[DocumentRequest.Status.REJECTED],
        "counts": counts,
        "status_rows": status_rows,
        "type_rows": by_type,
        "turnaround": _format_duration(average),
        "chart": {
            "status_labels": [row["label"] for row in status_rows],
            "status_counts": [row["count"] for row in status_rows],
            "type_labels": [row["document_type__code"] or "Document" for row in by_type],
            "type_counts": [row["total"] for row in by_type],
            "month_labels": [row["month"].strftime("%b %Y") for row in months],
            "month_counts": [row["total"] for row in months],
        },
    }


@require_http_methods(["GET", "POST"])
def login_view(request):
    if request.user.is_authenticated and (
        request.user.is_records_personnel or request.user.is_administrator
    ):
        return redirect("office:dashboard")
    form = OfficeAuthenticationForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.get_user())
        return redirect("office:dashboard")
    return render(request, "office/login.html", {"form": form})


def logout_view(request):
    logout(request)
    return redirect("office:login")


@office_required
def dashboard(request):
    queryset = visible_requests(request.user)
    return render(
        request,
        "office/dashboard.html",
        {
            "numbers": _dashboard_numbers(queryset),
            "recent": queryset.order_by("-submitted_at")[:8],
            "pending_queue": queryset.filter(
                status=DocumentRequest.Status.UNDER_VERIFICATION
            ).order_by("submitted_at")[:6],
        },
    )


@office_required
def request_list(request):
    queryset = visible_requests(request.user)
    status = request.GET.get("status", "")
    query = request.GET.get("q", "").strip()
    if status:
        queryset = queryset.filter(status=status)
    if query:
        queryset = queryset.filter(
            Q(request_number__icontains=query)
            | Q(student__username__icontains=query)
            | Q(student__student_profile__student_number__icontains=query)
        )
    return render(
        request,
        "office/request_list.html",
        {
            "requests": queryset.order_by("-submitted_at"),
            "status": status,
            "query": query,
            "statuses": DocumentRequest.Status.choices,
        },
    )


@office_required
@require_http_methods(["GET", "POST"])
def request_detail(request, pk):
    document_request = get_object_or_404(visible_requests(request.user), pk=pk)
    assign_form = AssignForm()
    reject_form = RejectForm()
    release_form = ReleaseForm()

    if request.method == "POST":
        action = request.POST.get("action")
        try:
            _apply_office_action(request, document_request, action)
        except (ValidationError, PermissionDenied) as exc:
            message = "; ".join(getattr(exc, "messages", [str(exc)]))
            messages.error(request, message)
        else:
            messages.success(request, "The request was updated.")
        return redirect("office:request_detail", pk=document_request.pk)

    next_actions = []
    for status in document_request.ALLOWED_TRANSITIONS[document_request.status]:
        if status == DocumentRequest.Status.RELEASED:
            continue
        if status == DocumentRequest.Status.REJECTED:
            continue
        next_actions.append(
            {"code": status, "label": NEXT_STATUS_LABELS.get(status, status)}
        )
    can_reject = (
        DocumentRequest.Status.REJECTED
        in document_request.ALLOWED_TRANSITIONS[document_request.status]
    )
    can_release = document_request.status == DocumentRequest.Status.READY_FOR_RELEASE
    can_assign = request.user.is_administrator and document_request.status not in {
        DocumentRequest.Status.RELEASED,
        DocumentRequest.Status.REJECTED,
    }
    return render(
        request,
        "office/request_detail.html",
        {
            "document_request": document_request,
            "events": document_request.events.select_related("actor"),
            "attachments": document_request.attachments.all(),
            "assign_form": assign_form,
            "reject_form": reject_form,
            "release_form": release_form,
            "next_actions": next_actions,
            "can_reject": can_reject,
            "can_release": can_release,
            "can_assign": can_assign,
        },
    )


def _apply_office_action(request, document_request, action):
    if action == "assign":
        form = AssignForm(request.POST)
        if not form.is_valid():
            raise ValidationError("Choose a staff member.")
        assign_staff(
            document_request=document_request,
            actor=request.user,
            assignee=form.cleaned_data["assignee"],
        )
        return
    if action == "status":
        change_status(
            document_request=document_request,
            actor=request.user,
            new_status=request.POST.get("status", ""),
            notes=request.POST.get("notes", ""),
        )
        return
    if action == "reject":
        form = RejectForm(request.POST)
        if not form.is_valid():
            raise ValidationError("Enter the reason for rejecting this request.")
        change_status(
            document_request=document_request,
            actor=request.user,
            new_status=DocumentRequest.Status.REJECTED,
            notes=form.cleaned_data["notes"],
        )
        return
    if action == "release":
        form = ReleaseForm(request.POST)
        if not form.is_valid():
            raise ValidationError("Complete the release details.")
        record_release(
            document_request=document_request,
            actor=request.user,
            **form.cleaned_data,
        )
        return
    raise ValidationError("That action is not available.")


@office_required
def catalog_list(request):
    form = DocumentTypeForm()
    requirement_form = RequirementForm()
    if request.method == "POST":
        if not request.user.is_administrator:
            messages.error(request, "Only an administrator can change the catalog.")
            return redirect("office:catalog")
        if request.POST.get("action") == "requirement":
            requirement_form = RequirementForm(request.POST)
            document_type = get_object_or_404(DocumentType, pk=request.POST.get("document_type"))
            if requirement_form.is_valid():
                DocumentRequirement.objects.create(
                    document_type=document_type,
                    **requirement_form.cleaned_data,
                )
                messages.success(request, "Requirement added.")
                return redirect("office:catalog")
        else:
            form = DocumentTypeForm(request.POST)
            if form.is_valid():
                DocumentType.objects.create(**form.cleaned_data)
                messages.success(request, "Document type saved.")
                return redirect("office:catalog")
    return render(
        request,
        "office/catalog_list.html",
        {
            "document_types": DocumentType.objects.prefetch_related("requirements"),
            "form": form,
            "requirement_form": requirement_form,
        },
    )


@administrator_required
@require_http_methods(["GET", "POST"])
def people(request):
    form = StaffCreateForm()
    edit_user = None
    edit_form = None
    if request.method == "POST" and request.POST.get("action") == "delete":
        person = get_object_or_404(User, pk=request.POST.get("user_id"))
        if person.pk == request.user.pk:
            messages.error(request, "You cannot delete your own account.")
            return redirect("office:people")
        if person.is_administrator and not User.objects.filter(
            role=User.Role.ADMINISTRATOR,
        ).exclude(pk=person.pk).exists():
            messages.error(request, "Keep at least one administrator account.")
            return redirect("office:people")
        username = person.username
        try:
            person.delete()
        except ProtectedError:
            messages.error(
                request,
                f"{username} cannot be deleted because this account is part of a document request. Open Edit and turn Active off instead.",
            )
            return redirect("office:people")
        messages.success(request, f"Account {username} was deleted.")
        return redirect("office:people")
    if request.method == "POST" and request.POST.get("action") == "update":
        edit_user = get_object_or_404(User, pk=request.POST.get("user_id"))
        edit_form = StaffEditForm(request.POST, instance_user=edit_user, actor=request.user)
        if edit_form.is_valid():
            edit_form.save()
            messages.success(request, f"Account {edit_user.username} was updated.")
            return redirect("office:people")
    elif request.method == "POST":
        form = StaffCreateForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            User.objects.create_user(
                username=data["username"],
                password=data["password"],
                first_name=data["first_name"],
                last_name=data["last_name"],
                role=data["role"],
                is_staff=data["role"] == User.Role.ADMINISTRATOR,
            )
            messages.success(request, f"Account {data['username']} was created.")
            return redirect("office:people")
    elif request.GET.get("edit"):
        edit_user = get_object_or_404(User, pk=request.GET.get("edit"))
        edit_form = StaffEditForm(instance_user=edit_user, actor=request.user)
    return render(
        request,
        "office/people.html",
        {
            "form": form,
            "edit_form": edit_form,
            "edit_user": edit_user,
            "users": User.objects.order_by("role", "username"),
        },
    )
