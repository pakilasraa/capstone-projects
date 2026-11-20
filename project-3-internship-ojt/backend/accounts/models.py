from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "admin", "Administrator"
        COORDINATOR = "coordinator", "Internship Coordinator"
        INTERN = "intern", "Intern / Student"
        SUPERVISOR = "supervisor", "Company Supervisor"

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.INTERN)
    phone = models.CharField(max_length=30, blank=True)
    student_id = models.CharField(max_length=50, blank=True)
    course = models.CharField(max_length=120, blank=True)
    year_level = models.CharField(max_length=40, blank=True)

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.role})"

    @property
    def is_admin_role(self):
        return self.role == self.Role.ADMIN or self.is_superuser

    @property
    def is_coordinator(self):
        return self.role == self.Role.COORDINATOR or self.is_admin_role

    @property
    def is_intern(self):
        return self.role == self.Role.INTERN

    @property
    def is_supervisor(self):
        return self.role == self.Role.SUPERVISOR
