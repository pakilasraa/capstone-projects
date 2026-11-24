from functools import wraps
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from accounts.models import StudentProfile, User
from catalog.models import DocumentRequirement, DocumentType
from docrequests.models import DocumentRequest
from docrequests.stats import build_request_stats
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
    _active_admin_count,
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


def _dashboard_numbers(queryset):
    return build_request_stats(queryset)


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


def _next_requirement_sort_order(document_type):
    last = document_type.requirements.order_by("-sort_order", "-id").first()
    return (last.sort_order + 1) if last else 1


def _swap_requirement_order(requirement, direction):
    siblings = list(requirement.document_type.requirements.order_by("sort_order", "id"))
    index = next((i for i, item in enumerate(siblings) if item.pk == requirement.pk), None)
    if index is None:
        return False
    target = index - 1 if direction == "up" else index + 1
    if target < 0 or target >= len(siblings):
        return False
    other = siblings[target]
    requirement.sort_order, other.sort_order = other.sort_order, requirement.sort_order
    if requirement.sort_order == other.sort_order:
        requirement.sort_order = index + 1
        other.sort_order = target + 1
    requirement.save(update_fields=["sort_order"])
    other.save(update_fields=["sort_order"])
    return True


@office_required
def catalog_list(request):
    add_form = DocumentTypeForm()
    edit_form = None
    requirement_form = RequirementForm()
    open_modal = ""
    manage_type_id = None
    edit_type_id = None
    edit_requirement_id = None
    view_type_id = None

    if request.method == "GET":
        open_modal = request.GET.get("modal", "")
        manage_type_id = request.GET.get("manage")
        edit_type_id = request.GET.get("edit")
        edit_requirement_id = request.GET.get("edit_requirement")
        view_type_id = request.GET.get("view")

    if request.method == "POST":
        if not request.user.is_administrator:
            messages.error(request, "Only an administrator can change the catalog.")
            return redirect("office:catalog")

        action = request.POST.get("action", "")

        if action == "create_type":
            add_form = DocumentTypeForm(request.POST)
            if add_form.is_valid():
                DocumentType.objects.create(**add_form.cleaned_data)
                messages.success(request, "Document type saved.")
                return redirect("office:catalog")
            open_modal = "add-type"

        elif action == "update_type":
            document_type = get_object_or_404(DocumentType, pk=request.POST.get("document_type_id"))
            edit_form = DocumentTypeForm(request.POST, instance=document_type)
            if edit_form.is_valid():
                for field, value in edit_form.cleaned_data.items():
                    setattr(document_type, field, value)
                document_type.save()
                messages.success(request, "Document type updated.")
                return redirect("office:catalog")
            open_modal = "edit-type"
            edit_type_id = str(document_type.pk)

        elif action == "toggle_type":
            document_type = get_object_or_404(DocumentType, pk=request.POST.get("document_type_id"))
            document_type.is_active = not document_type.is_active
            document_type.save(update_fields=["is_active", "updated_at"])
            state = "activated" if document_type.is_active else "deactivated"
            messages.success(request, f"{document_type.code} {state}.")
            return redirect("office:catalog")

        elif action == "create_requirement":
            document_type = get_object_or_404(DocumentType, pk=request.POST.get("document_type_id"))
            requirement_form = RequirementForm(request.POST)
            if requirement_form.is_valid():
                DocumentRequirement.objects.create(
                    document_type=document_type,
                    sort_order=_next_requirement_sort_order(document_type),
                    **requirement_form.cleaned_data,
                )
                messages.success(request, "Requirement added.")
                return redirect(f"{reverse('office:catalog')}?manage={document_type.pk}&modal=manage")
            open_modal = "manage"
            manage_type_id = str(document_type.pk)

        elif action == "update_requirement":
            requirement = get_object_or_404(
                DocumentRequirement,
                pk=request.POST.get("requirement_id"),
            )
            requirement_form = RequirementForm(request.POST, instance=requirement)
            if requirement_form.is_valid():
                for field, value in requirement_form.cleaned_data.items():
                    setattr(requirement, field, value)
                requirement.save()
                messages.success(request, "Requirement updated.")
                return redirect(
                    f"{reverse('office:catalog')}?manage={requirement.document_type_id}&modal=manage"
                )
            open_modal = "edit-req"
            manage_type_id = str(requirement.document_type_id)
            edit_requirement_id = str(requirement.pk)

        elif action == "deactivate_requirement":
            requirement = get_object_or_404(
                DocumentRequirement,
                pk=request.POST.get("requirement_id"),
            )
            requirement.is_active = False
            requirement.save(update_fields=["is_active"])
            messages.success(request, f"“{requirement.description}” deactivated.")
            return redirect(
                f"{reverse('office:catalog')}?manage={requirement.document_type_id}&modal=manage"
            )

        elif action == "activate_requirement":
            requirement = get_object_or_404(
                DocumentRequirement,
                pk=request.POST.get("requirement_id"),
            )
            requirement.is_active = True
            requirement.save(update_fields=["is_active"])
            messages.success(request, f"“{requirement.description}” activated.")
            return redirect(
                f"{reverse('office:catalog')}?manage={requirement.document_type_id}&modal=manage"
            )

        elif action == "delete_requirement":
            requirement = get_object_or_404(
                DocumentRequirement,
                pk=request.POST.get("requirement_id"),
            )
            document_type_id = requirement.document_type_id
            if requirement.attachments.exists():
                requirement.is_active = False
                requirement.save(update_fields=["is_active"])
                messages.warning(
                    request,
                    f"“{requirement.description}” is linked to existing requests, "
                    "so it was deactivated instead of deleted.",
                )
            else:
                label = requirement.description
                requirement.delete()
                messages.success(request, f"“{label}” deleted.")
            return redirect(f"{reverse('office:catalog')}?manage={document_type_id}&modal=manage")

        elif action == "move_requirement":
            requirement = get_object_or_404(
                DocumentRequirement,
                pk=request.POST.get("requirement_id"),
            )
            direction = request.POST.get("direction", "")
            if _swap_requirement_order(requirement, direction):
                messages.success(request, "Requirement order updated.")
            return redirect(
                f"{reverse('office:catalog')}?manage={requirement.document_type_id}&modal=manage"
            )

        else:
            messages.error(request, "That catalog action is not available.")
            return redirect("office:catalog")

    document_types = DocumentType.objects.prefetch_related("requirements")
    edit_instance = None
    if edit_type_id:
        edit_instance = DocumentType.objects.filter(pk=edit_type_id).first()
        if edit_instance is not None and edit_form is None:
            edit_form = DocumentTypeForm(instance=edit_instance)

    manage_instance = None
    if manage_type_id:
        manage_instance = (
            DocumentType.objects.prefetch_related("requirements")
            .filter(pk=manage_type_id)
            .first()
        )

    view_instance = None
    if view_type_id:
        view_instance = (
            DocumentType.objects.prefetch_related("requirements")
            .filter(pk=view_type_id)
            .first()
        )

    edit_requirement = None
    if edit_requirement_id:
        edit_requirement = DocumentRequirement.objects.filter(pk=edit_requirement_id).first()

    return render(
        request,
        "office/catalog_list.html",
        {
            "document_types": document_types,
            "add_form": add_form,
            "edit_form": edit_form,
            "requirement_form": requirement_form,
            "open_modal": open_modal,
            "edit_instance": edit_instance,
            "manage_instance": manage_instance,
            "view_instance": view_instance,
            "edit_requirement": edit_requirement,
        },
    )


def _people_list_url(params):
    query = {}
    for key in ("q", "role", "status", "sort", "page"):
        value = (params.get(key) or "").strip()
        if not value:
            continue
        if key == "sort" and value == "name":
            continue
        query[key] = value
    if query:
        return f"{reverse('office:people')}?{urlencode(query)}"
    return reverse("office:people")


def _people_filter_params(source):
    # Prefer filter_* keys on POST so they do not collide with account form fields.
    def pick(*keys):
        for key in keys:
            value = source.get(key)
            if value is not None and str(value).strip() != "":
                return str(value).strip()
        return ""

    sort = pick("filter_sort", "sort") or "name"
    return {
        "q": pick("filter_q", "q"),
        "role": pick("filter_role"),
        "status": pick("filter_status", "status"),
        "sort": sort,
        "page": pick("filter_page", "page"),
    }


def _people_queryset(filters):
    queryset = User.objects.select_related("student_profile")
    query = filters["q"]
    if query:
        queryset = queryset.filter(
            Q(username__icontains=query)
            | Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
            | Q(email__icontains=query)
            | Q(student_profile__student_number__icontains=query)
            | Q(student_profile__contact_number__icontains=query)
        )
    role = filters["role"]
    if role in {choice.value for choice in User.Role}:
        queryset = queryset.filter(role=role)
    status = filters["status"]
    if status == "active":
        queryset = queryset.filter(is_active=True)
    elif status == "inactive":
        queryset = queryset.filter(is_active=False)

    sort = filters["sort"]
    sort_map = {
        "name": ("first_name", "last_name", "username"),
        "username": ("username",),
        "created": ("-date_joined", "username"),
        "status": ("-is_active", "first_name", "username"),
        "role": ("role", "first_name", "username"),
    }
    return queryset.order_by(*sort_map.get(sort, sort_map["name"]))


def _people_stats():
    aggregates = User.objects.aggregate(
        total=Count("id"),
        students=Count("id", filter=Q(role=User.Role.STUDENT)),
        staff=Count(
            "id",
            filter=Q(
                role__in=[User.Role.RECORDS_PERSONNEL, User.Role.ADMINISTRATOR]
            ),
        ),
        active=Count("id", filter=Q(is_active=True)),
        inactive=Count("id", filter=Q(is_active=False)),
    )
    return aggregates


@administrator_required
@require_http_methods(["GET", "POST"])
def people(request):
    create_form = StaffCreateForm()
    edit_user = None
    edit_form = None
    view_user = None
    open_modal = ""
    filters = _people_filter_params(request.GET)

    if request.method == "POST":
        action = request.POST.get("action", "create")
        filters = _people_filter_params(request.POST)
        list_url = _people_list_url(filters)

        if action == "delete":
            person = get_object_or_404(User, pk=request.POST.get("user_id"))
            if person.pk == request.user.pk:
                messages.error(request, "You cannot delete your own account.")
                return redirect(list_url)
            if person.is_administrator and _active_admin_count(exclude_pk=person.pk) == 0:
                messages.error(request, "Keep at least one administrator account.")
                return redirect(list_url)
            username = person.username
            try:
                person.delete()
            except ProtectedError:
                messages.error(
                    request,
                    f"{username} cannot be deleted because this account is part of a "
                    "document request. Deactivate the account instead.",
                )
                return redirect(list_url)
            messages.success(request, f"Account {username} was deleted.")
            return redirect(list_url)

        if action == "deactivate":
            person = get_object_or_404(User, pk=request.POST.get("user_id"))
            if person.pk == request.user.pk:
                messages.error(request, "You cannot deactivate your own account.")
                return redirect(list_url)
            if person.is_administrator and _active_admin_count(exclude_pk=person.pk) == 0:
                messages.error(request, "Keep at least one active administrator account.")
                return redirect(list_url)
            person.is_active = False
            person.save(update_fields=["is_active"])
            messages.success(
                request,
                f"{person.username} was deactivated and can no longer sign in.",
            )
            return redirect(list_url)

        if action == "activate":
            person = get_object_or_404(User, pk=request.POST.get("user_id"))
            person.is_active = True
            person.save(update_fields=["is_active"])
            messages.success(request, f"{person.username} was activated.")
            return redirect(list_url)

        if action == "update":
            edit_user = get_object_or_404(User, pk=request.POST.get("user_id"))
            edit_form = StaffEditForm(request.POST, instance_user=edit_user, actor=request.user)
            if edit_form.is_valid():
                edit_form.save()
                messages.success(request, f"Account {edit_user.username} was updated.")
                return redirect(list_url)
            open_modal = "edit"
            filters = _people_filter_params(request.POST)

        elif action == "create":
            create_form = StaffCreateForm(request.POST)
            if create_form.is_valid():
                data = create_form.cleaned_data
                with transaction.atomic():
                    user = User.objects.create_user(
                        username=data["username"],
                        password=data["password"],
                        first_name=data["first_name"],
                        last_name=data["last_name"],
                        email=data.get("email") or "",
                        role=data["role"],
                        is_active=bool(data.get("is_active")),
                        is_staff=data["role"] == User.Role.ADMINISTRATOR,
                    )
                    if data["role"] == User.Role.STUDENT:
                        StudentProfile.objects.create(
                            user=user,
                            student_number=data["student_number"].strip(),
                            program=data["program"].strip(),
                            year_level=data["year_level"].strip(),
                            contact_number=data["contact_number"].strip(),
                        )
                messages.success(request, f"Account {data['username']} was created.")
                return redirect(list_url)
            open_modal = "add"
        else:
            messages.error(request, "That people action is not available.")
            return redirect(list_url)

    if request.method == "GET":
        # GET list filters use plain q/role/status/sort query params.
        filters = {
            "q": (request.GET.get("q") or "").strip(),
            "role": (request.GET.get("role") or "").strip(),
            "status": (request.GET.get("status") or "").strip(),
            "sort": (request.GET.get("sort") or "name").strip() or "name",
            "page": (request.GET.get("page") or "").strip(),
        }
        if request.GET.get("edit"):
            edit_user = get_object_or_404(User, pk=request.GET.get("edit"))
            edit_form = StaffEditForm(instance_user=edit_user, actor=request.user)
            open_modal = "edit"
        if request.GET.get("view"):
            view_user = get_object_or_404(
                User.objects.select_related("student_profile"),
                pk=request.GET.get("view"),
            )
            open_modal = "view"
        if request.GET.get("modal") == "add":
            open_modal = "add"

    users = _people_queryset(filters)
    paginator = Paginator(users, 12)
    page_obj = paginator.get_page(filters["page"] or 1)

    return render(
        request,
        "office/people.html",
        {
            "create_form": create_form,
            "edit_form": edit_form,
            "edit_user": edit_user,
            "view_user": view_user,
            "open_modal": open_modal,
            "users": page_obj.object_list,
            "page_obj": page_obj,
            "paginator": paginator,
            "filters": filters,
            "stats": _people_stats(),
            "role_choices": User.Role.choices,
            "filter_query": urlencode(
                {key: value for key, value in filters.items() if value and key != "page"}
            ),
        },
    )
