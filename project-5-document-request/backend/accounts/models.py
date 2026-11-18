from django.contrib.auth.models import AbstractUser, UserManager as DjangoUserManager
from django.db import models


class UserManager(DjangoUserManager):
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        # The technical Django superuser is an application administrator.
        extra_fields.setdefault("role", self.model.Role.ADMINISTRATOR)
        return super().create_superuser(username, email, password, **extra_fields)


class User(AbstractUser):
    """Login account for a student, records staff member, or administrator."""

    class Role(models.TextChoices):
        STUDENT = "student", "Student"
        RECORDS_PERSONNEL = "records_personnel", "Records Office Personnel"
        ADMINISTRATOR = "administrator", "Administrator"

    role = models.CharField(
        max_length=32,
        choices=Role.choices,
        default=Role.STUDENT,
    )

    objects = UserManager()

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"

    @property
    def is_student(self):
        return self.role == self.Role.STUDENT

    @property
    def is_records_personnel(self):
        return self.role == self.Role.RECORDS_PERSONNEL

    @property
    def is_administrator(self):
        return self.role == self.Role.ADMINISTRATOR


class StudentProfile(models.Model):
    """School details for a user whose role is student."""

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="student_profile",
    )
    student_number = models.CharField(max_length=32, unique=True)
    program = models.CharField(max_length=120)
    year_level = models.CharField(max_length=32)
    contact_number = models.CharField(max_length=32)

    class Meta:
        verbose_name = "student profile"
        verbose_name_plural = "student profiles"

    def __str__(self):
        name = self.user.get_full_name() or self.user.username
        return f"{self.student_number} ({name})"
