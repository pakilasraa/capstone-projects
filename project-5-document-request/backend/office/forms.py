from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from accounts.models import User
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
    code = forms.CharField(max_length=20)
    name = forms.CharField(max_length=150)
    description = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 2}))
    guidelines = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}))
    is_active = forms.BooleanField(required=False, initial=True)


class RequirementForm(BootstrapForm):
    description = forms.CharField(max_length=255, label="Requirement")
    is_mandatory = forms.BooleanField(required=False, initial=True)


class StaffCreateForm(BootstrapForm):
    username = forms.CharField(max_length=150, widget=forms.TextInput(attrs={"autocomplete": "off"}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))
    password_confirm = forms.CharField(
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        label="Confirm password",
    )
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    role = forms.ChoiceField(
        choices=[
            (User.Role.RECORDS_PERSONNEL, "Records Office Personnel"),
            (User.Role.ADMINISTRATOR, "Administrator"),
        ]
    )

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError("That username is already taken.")
        return username

    def clean(self):
        cleaned = super().clean()
        password = cleaned.get("password")
        confirm = cleaned.get("password_confirm")
        if password and confirm and password != confirm:
            self.add_error("password_confirm", "Passwords do not match.")
        if password:
            validate_password(password)
        return cleaned


class StaffEditForm(BootstrapForm):
    """Updates an existing account. The username stays the sign-in name."""

    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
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

    def __init__(self, *args, instance_user, actor, **kwargs):
        self.instance_user = instance_user
        self.actor = actor
        super().__init__(*args, **kwargs)
        if instance_user.is_student:
            self.fields.pop("role")
        else:
            self.fields["role"].initial = instance_user.role
        self.fields["first_name"].initial = instance_user.first_name
        self.fields["last_name"].initial = instance_user.last_name
        self.fields["is_active"].initial = instance_user.is_active

    def clean(self):
        cleaned = super().clean()
        if self.instance_user.pk == self.actor.pk and not cleaned.get("is_active"):
            self.add_error("is_active", "You cannot deactivate your own account.")
        if (
            self.instance_user.pk == self.actor.pk
            and cleaned.get("role")
            and cleaned.get("role") != User.Role.ADMINISTRATOR
        ):
            self.add_error("role", "You cannot remove your own administrator role.")
        password = cleaned.get("password") or ""
        confirm = cleaned.get("password_confirm") or ""
        if password or confirm:
            if password != confirm:
                self.add_error("password_confirm", "Passwords do not match.")
            elif password:
                validate_password(password, self.instance_user)
        return cleaned

    def save(self):
        user = self.instance_user
        user.first_name = self.cleaned_data["first_name"].strip()
        user.last_name = self.cleaned_data["last_name"].strip()
        user.is_active = bool(self.cleaned_data.get("is_active"))
        role = self.cleaned_data.get("role")
        if role:
            user.role = role
            user.is_staff = role == User.Role.ADMINISTRATOR
        password = self.cleaned_data.get("password")
        if password:
            user.set_password(password)
        user.save()
        return user
