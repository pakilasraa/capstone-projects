from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Sum
from django.utils import timezone


class Organization(models.Model):
    name = models.CharField(max_length=200)
    address = models.TextField(blank=True)
    contact_person = models.CharField(max_length=120, blank=True)
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=40, blank=True)
    website = models.URLField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class OrganizationSite(models.Model):
    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="sites"
    )
    name = models.CharField(max_length=120)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)

    def __str__(self):
        return f"{self.organization.name} - {self.name}"


class SupervisorAssignment(models.Model):
    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="supervisors"
    )
    supervisor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="supervised_organizations",
        limit_choices_to={"role": "supervisor"},
    )
    site = models.ForeignKey(
        OrganizationSite,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="supervisors",
    )
    is_primary = models.BooleanField(default=True)

    class Meta:
        unique_together = ("organization", "supervisor")

    def __str__(self):
        return f"{self.supervisor} @ {self.organization}"


class Placement(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACTIVE = "active", "Active"
        COMPLETED = "completed", "Completed"
        TERMINATED = "terminated", "Terminated"

    intern = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="placements",
        limit_choices_to={"role": "intern"},
    )
    organization = models.ForeignKey(
        Organization, on_delete=models.PROTECT, related_name="placements"
    )
    site = models.ForeignKey(
        OrganizationSite,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="placements",
    )
    supervisor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="supervised_placements",
        limit_choices_to={"role": "supervisor"},
    )
    required_hours = models.DecimalField(max_digits=7, decimal_places=2, default=Decimal("486.00"))
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    position_title = models.CharField(max_length=120, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.intern} → {self.organization}"

    @property
    def validated_hours(self):
        total = self.attendance_records.filter(status=AttendanceRecord.Status.APPROVED).aggregate(
            total=Sum("hours")
        )["total"]
        return total or Decimal("0.00")

    @property
    def remaining_hours(self):
        remaining = self.required_hours - self.validated_hours
        return remaining if remaining > 0 else Decimal("0.00")

    @property
    def progress_percent(self):
        if self.required_hours <= 0:
            return 0
        pct = (self.validated_hours / self.required_hours) * 100
        return float(min(pct, Decimal("100")))


class AttendanceRecord(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    placement = models.ForeignKey(
        Placement, on_delete=models.CASCADE, related_name="attendance_records"
    )
    date = models.DateField(default=timezone.localdate)
    time_in = models.DateTimeField()
    time_out = models.DateTimeField(null=True, blank=True)
    hours = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.00"))
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    location_label = models.CharField(max_length=255, blank=True)
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_attendance",
    )
    review_notes = models.TextField(blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-time_in"]
        unique_together = ("placement", "date")

    def __str__(self):
        return f"{self.placement.intern} - {self.date} ({self.status})"

    def clean(self):
        if self.time_out and self.time_out <= self.time_in:
            raise ValidationError("Time out must be after time in.")

    def recalculate_hours(self):
        if self.time_in and self.time_out:
            delta = self.time_out - self.time_in
            self.hours = Decimal(delta.total_seconds() / 3600).quantize(Decimal("0.01"))
        else:
            self.hours = Decimal("0.00")

    def save(self, *args, **kwargs):
        self.recalculate_hours()
        super().save(*args, **kwargs)


class Accomplishment(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    placement = models.ForeignKey(
        Placement, on_delete=models.CASCADE, related_name="accomplishments"
    )
    date = models.DateField(default=timezone.localdate)
    title = models.CharField(max_length=200)
    narrative = models.TextField()
    attachment = models.FileField(upload_to="accomplishments/%Y/%m/", blank=True, null=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_accomplishments",
    )
    review_notes = models.TextField(blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-created_at"]

    def __str__(self):
        return f"{self.title} ({self.date})"


class Evaluation(models.Model):
    placement = models.OneToOneField(
        Placement, on_delete=models.CASCADE, related_name="evaluation"
    )
    supervisor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="evaluations_given",
    )
    technical_skills = models.PositiveSmallIntegerField(default=3)
    communication = models.PositiveSmallIntegerField(default=3)
    professionalism = models.PositiveSmallIntegerField(default=3)
    teamwork = models.PositiveSmallIntegerField(default=3)
    adaptability = models.PositiveSmallIntegerField(default=3)
    overall_rating = models.DecimalField(max_digits=3, decimal_places=2, default=Decimal("3.00"))
    comments = models.TextField(blank=True)
    recommendation = models.TextField(blank=True)
    submitted_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Evaluation for {self.placement}"

    def compute_overall(self):
        scores = [
            self.technical_skills,
            self.communication,
            self.professionalism,
            self.teamwork,
            self.adaptability,
        ]
        avg = sum(scores) / len(scores)
        self.overall_rating = Decimal(str(round(avg, 2)))

    def save(self, *args, **kwargs):
        self.compute_overall()
        super().save(*args, **kwargs)


class Notification(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications"
    )
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    link = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user}: {self.title}"
