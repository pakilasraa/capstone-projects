from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from accounts.models import StudentProfile, User
from docrequests.models import ReleaseRecord


def apply_bootstrap(form):
    for field in form.fields.values():
        css = field.widget.attrs.get("class", "")
        if isinstance(field.widget, forms.CheckboxInput):
            widget_class = "form-check-input"
        elif isinstance(field.widget, forms.Select):
            widget_class = "form-select"
        else:
            widget_class = "form-control"
        field.widget.attrs["class"] = f"{css} {widget_class}".strip()


class OfficeAuthenticationForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        apply_bootstrap(self)

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if user.is_student:
            raise ValidationError(
                "Students sign in through the mobile app. This website is for the records office.",
                code="student_not_allowed",
            )


class AssignForm(forms.Form):
    assignee = forms.ModelChoiceField(queryset=User.objects.none(), label="Assign to")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        apply_bootstrap(self)
        self.fields["assignee"].queryset = User.objects.filter(
            role__in=[User.Role.RECORDS_PERSONNEL, User.Role.ADMINISTRATOR],
            is_active=True,
        ).order_by("username")


class RejectForm(forms.Form):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        apply_bootstrap(self)

    notes = forms.CharField(
        label="Reason for rejection",
        widget=forms.Textarea(attrs={"rows": 3}),
    )


class BootstrapForm(forms.Form):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        apply_bootstrap(self)


class ReleaseForm(BootstrapForm):
    recipient_name = forms.CharField(max_length=150, label="Recipient")
    delivery_method = forms.ChoiceField(
        choices=ReleaseRecord.DeliveryMethod.choices,
        label="Delivery method",
    )
    instructions = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 3}),
        label="Release instructions",
        help_text="Tell the student where and how to claim the document.",
    )


class DocumentTypeForm(BootstrapForm):
    code = forms.CharField(max_length=20, label="Document abbreviation")
    name = forms.CharField(max_length=150, label="Document name")
    description = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 2}),
        label="Description",
    )
    guidelines = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 3}),
        label="Guidelines",
        help_text="Shown to students when they select this document type.",
    )
    is_active = forms.BooleanField(required=False, initial=True, label="Active")

    def __init__(self, *args, instance=None, **kwargs):
        self.instance = instance
        super().__init__(*args, **kwargs)
        if instance is not None:
            self.fields["code"].initial = instance.code
            self.fields["name"].initial = instance.name
            self.fields["description"].initial = instance.description
            self.fields["guidelines"].initial = instance.guidelines
            self.fields["is_active"].initial = instance.is_active

    def clean_code(self):
        from catalog.models import DocumentType

        code = self.cleaned_data["code"].strip().upper()
        queryset = DocumentType.objects.filter(code__iexact=code)
        if self.instance is not None:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise ValidationError("That document abbreviation is already in use.")
        return code

    def clean_name(self):
        from catalog.models import DocumentType

        name = self.cleaned_data["name"].strip()
        queryset = DocumentType.objects.filter(name__iexact=name)
        if self.instance is not None:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise ValidationError("That document name is already in use.")
        return name


class RequirementForm(BootstrapForm):
    description = forms.CharField(max_length=255, label="Requirement name")
    is_mandatory = forms.BooleanField(required=False, initial=True, label="Required")
    is_active = forms.BooleanField(required=False, initial=True, label="Active")

    def __init__(self, *args, instance=None, **kwargs):
        self.instance = instance
        super().__init__(*args, **kwargs)
        if instance is not None:
            self.fields["description"].initial = instance.description
            self.fields["is_mandatory"].initial = instance.is_mandatory
            self.fields["is_active"].initial = instance.is_active


def _active_admin_count(*, exclude_pk=None):
    queryset = User.objects.filter(role=User.Role.ADMINISTRATOR, is_active=True)
    if exclude_pk is not None:
        queryset = queryset.exclude(pk=exclude_pk)
    return queryset.count()


class StaffCreateForm(BootstrapForm):
    """Create a student, records staff, or administrator account."""

    first_name = forms.CharField(max_length=150, label="First name")
    last_name = forms.CharField(max_length=150, label="Last name")
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={"autocomplete": "off"}),
    )
    email = forms.EmailField(required=False, label="Email")
    password = forms.CharField(widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))
    password_confirm = forms.CharField(
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        label="Confirm password",
    )
    role = forms.ChoiceField(
        choices=[
            (User.Role.STUDENT, "Student"),
            (User.Role.RECORDS_PERSONNEL, "Records Office Personnel"),
            (User.Role.ADMINISTRATOR, "Administrator"),
        ]
    )
    is_active = forms.BooleanField(required=False, initial=True, label="Active")
    student_number = forms.CharField(max_length=32, required=False, label="Student number")
    program = forms.CharField(max_length=120, required=False, label="Program")
    year_level = forms.CharField(max_length=32, required=False, label="Year level")
    contact_number = forms.CharField(max_length=32, required=False, label="Contact number")

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError("That username is already taken.")
        return username

    def clean_email(self):
        email = (self.cleaned_data.get("email") or "").strip()
        if email and User.objects.filter(email__iexact=email).exists():
            raise ValidationError("That email is already in use.")
        return email

    def clean_student_number(self):
        value = (self.cleaned_data.get("student_number") or "").strip()
        if value and StudentProfile.objects.filter(student_number__iexact=value).exists():
            raise ValidationError("That student number is already registered.")
        return value

    def clean(self):
        cleaned = super().clean()
        password = cleaned.get("password")
        confirm = cleaned.get("password_confirm")
        if password and confirm and password != confirm:
            self.add_error("password_confirm", "Passwords do not match.")
        if password:
            try:
                validate_password(password)
            except ValidationError as error:
                self.add_error("password", error)
        role = cleaned.get("role")
        if role == User.Role.STUDENT:
            for field in ("student_number", "program", "year_level", "contact_number"):
                if not (cleaned.get(field) or "").strip():
                    self.add_error(field, "This field is required for student accounts.")
        return cleaned


class StaffEditForm(BootstrapForm):
    """Updates an existing account. The username stays the sign-in name."""

    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    email = forms.EmailField(required=False, label="Email")
    role = forms.ChoiceField(
        required=False,
        choices=[
            (User.Role.RECORDS_PERSONNEL, "Records Office Personnel"),
            (User.Role.ADMINISTRATOR, "Administrator"),
        ],
    )
    is_active = forms.BooleanField(required=False, label="Active")
    password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        label="New password",
    )
    password_confirm = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        label="Confirm new password",
    )
    student_number = forms.CharField(max_length=32, required=False, label="Student number")
    program = forms.CharField(max_length=120, required=False, label="Program")
    year_level = forms.CharField(max_length=32, required=False, label="Year level")
    contact_number = forms.CharField(max_length=32, required=False, label="Contact number")

    def __init__(self, *args, instance_user, actor, **kwargs):
        self.instance_user = instance_user
        self.actor = actor
        super().__init__(*args, **kwargs)
        if instance_user.is_student:
            self.fields.pop("role")
            profile = getattr(instance_user, "student_profile", None)
            if profile is not None:
                self.fields["student_number"].initial = profile.student_number
                self.fields["program"].initial = profile.program
                self.fields["year_level"].initial = profile.year_level
                self.fields["contact_number"].initial = profile.contact_number
        else:
            self.fields.pop("student_number")
            self.fields.pop("program")
            self.fields.pop("year_level")
            self.fields.pop("contact_number")
            self.fields["role"].initial = instance_user.role
        self.fields["first_name"].initial = instance_user.first_name
        self.fields["last_name"].initial = instance_user.last_name
        self.fields["email"].initial = instance_user.email
        self.fields["is_active"].initial = instance_user.is_active

    def clean_email(self):
        email = (self.cleaned_data.get("email") or "").strip()
        if (
            email
            and User.objects.filter(email__iexact=email)
            .exclude(pk=self.instance_user.pk)
            .exists()
        ):
            raise ValidationError("That email is already in use.")
        return email

    def clean_student_number(self):
        value = (self.cleaned_data.get("student_number") or "").strip()
        if not value:
            return value
        queryset = StudentProfile.objects.filter(student_number__iexact=value)
        profile = getattr(self.instance_user, "student_profile", None)
        if profile is not None:
            queryset = queryset.exclude(pk=profile.pk)
        if queryset.exists():
            raise ValidationError("That student number is already registered.")
        return value

    def clean(self):
        cleaned = super().clean()
        becoming_inactive = not cleaned.get("is_active")
        if self.instance_user.pk == self.actor.pk and becoming_inactive:
            self.add_error("is_active", "You cannot deactivate your own account.")
        if (
            self.instance_user.is_administrator
            and becoming_inactive
            and _active_admin_count(exclude_pk=self.instance_user.pk) == 0
        ):
            self.add_error("is_active", "Keep at least one active administrator account.")
        if (
            self.instance_user.pk == self.actor.pk
            and cleaned.get("role")
            and cleaned.get("role") != User.Role.ADMINISTRATOR
        ):
            self.add_error("role", "You cannot remove your own administrator role.")
        if (
            self.instance_user.is_administrator
            and cleaned.get("role")
            and cleaned.get("role") != User.Role.ADMINISTRATOR
            and _active_admin_count(exclude_pk=self.instance_user.pk) == 0
        ):
            self.add_error("role", "Keep at least one active administrator account.")
        if self.instance_user.is_student:
            for field in ("student_number", "program", "year_level", "contact_number"):
                if not (cleaned.get(field) or "").strip():
                    self.add_error(field, "This field is required for student accounts.")
        password = cleaned.get("password") or ""
        confirm = cleaned.get("password_confirm") or ""
        if password or confirm:
            if password != confirm:
                self.add_error("password_confirm", "Passwords do not match.")
            elif password:
                try:
                    validate_password(password, self.instance_user)
                except ValidationError as error:
                    self.add_error("password", error)
        return cleaned

    def save(self):
        from django.db import transaction

        user = self.instance_user
        user.first_name = self.cleaned_data["first_name"].strip()
        user.last_name = self.cleaned_data["last_name"].strip()
        user.email = (self.cleaned_data.get("email") or "").strip()
        user.is_active = bool(self.cleaned_data.get("is_active"))
        role = self.cleaned_data.get("role")
        if role:
            user.role = role
            user.is_staff = role == User.Role.ADMINISTRATOR
        password = self.cleaned_data.get("password")
        with transaction.atomic():
            if password:
                user.set_password(password)
            user.save()
            if user.is_student:
                profile, _created = StudentProfile.objects.get_or_create(user=user)
                profile.student_number = self.cleaned_data["student_number"].strip()
                profile.program = self.cleaned_data["program"].strip()
                profile.year_level = self.cleaned_data["year_level"].strip()
                profile.contact_number = self.cleaned_data["contact_number"].strip()
                profile.save()
        return user
