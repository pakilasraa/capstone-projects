from datetime import datetime, time, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from internships.models import (
    Accomplishment,
    AttendanceRecord,
    Evaluation,
    Organization,
    OrganizationSite,
    Placement,
    SupervisorAssignment,
)

User = get_user_model()


class Command(BaseCommand):
    help = "Seed demo users, organizations, placements, and sample submissions."

    def handle(self, *args, **options):
        admin, _ = User.objects.get_or_create(
            username="admin",
            defaults={
                "email": "admin@university.edu",
                "role": User.Role.ADMIN,
                "first_name": "System",
                "last_name": "Admin",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        admin.set_password("Admin@12345")
        admin.role = User.Role.ADMIN
        admin.is_staff = True
        admin.is_superuser = True
        admin.save()

        coordinator, _ = User.objects.get_or_create(
            username="coordinator",
            defaults={
                "email": "coordinator@university.edu",
                "role": User.Role.COORDINATOR,
                "first_name": "Carla",
                "last_name": "Reyes",
                "is_staff": True,
            },
        )
        coordinator.set_password("Coord@12345")
        coordinator.role = User.Role.COORDINATOR
        coordinator.is_staff = True
        coordinator.save()

        supervisor, _ = User.objects.get_or_create(
            username="supervisor",
            defaults={
                "email": "supervisor@acmecorp.ph",
                "role": User.Role.SUPERVISOR,
                "first_name": "Marco",
                "last_name": "Santos",
                "phone": "09171234567",
            },
        )
        supervisor.set_password("Super@12345")
        supervisor.role = User.Role.SUPERVISOR
        supervisor.save()

        intern, _ = User.objects.get_or_create(
            username="intern",
            defaults={
                "email": "intern@student.edu",
                "role": User.Role.INTERN,
                "first_name": "Ana",
                "last_name": "Dela Cruz",
                "student_id": "2022-00123",
                "course": "BS Information Technology",
                "year_level": "4th Year",
                "phone": "09181234567",
            },
        )
        intern.set_password("Intern@12345")
        intern.role = User.Role.INTERN
        intern.save()

        org, _ = Organization.objects.get_or_create(
            name="Acme Digital Solutions",
            defaults={
                "address": "12 Innovation Drive, Quezon City",
                "contact_person": "Marco Santos",
                "contact_email": "hr@acmecorp.ph",
                "contact_phone": "028123456",
                "website": "https://example.com",
            },
        )
        site, _ = OrganizationSite.objects.get_or_create(
            organization=org,
            name="QC Headquarters",
            defaults={"address": "12 Innovation Drive", "city": "Quezon City"},
        )
        SupervisorAssignment.objects.get_or_create(
            organization=org,
            supervisor=supervisor,
            defaults={"site": site, "is_primary": True},
        )

        placement, _ = Placement.objects.get_or_create(
            intern=intern,
            organization=org,
            defaults={
                "site": site,
                "supervisor": supervisor,
                "required_hours": Decimal("486.00"),
                "start_date": timezone.localdate() - timedelta(days=14),
                "status": Placement.Status.ACTIVE,
                "position_title": "Software Development Intern",
                "notes": "Full-stack support for campus portal redesign.",
            },
        )

        now = timezone.now()
        for offset in range(3):
            day = timezone.localdate() - timedelta(days=offset + 1)
            time_in = timezone.make_aware(datetime.combine(day, time(8, 30)))
            time_out = timezone.make_aware(datetime.combine(day, time(17, 0)))
            record, created = AttendanceRecord.objects.get_or_create(
                placement=placement,
                date=day,
                defaults={
                    "time_in": time_in,
                    "time_out": time_out,
                    "latitude": Decimal("14.676000"),
                    "longitude": Decimal("121.043700"),
                    "location_label": "Acme QC HQ",
                    "notes": "Regular shift",
                },
            )
            if created:
                if offset:
                    record.status = AttendanceRecord.Status.APPROVED
                    record.reviewed_by = supervisor
                    record.reviewed_at = now
                else:
                    record.status = AttendanceRecord.Status.PENDING
                record.save()

        Accomplishment.objects.get_or_create(
            placement=placement,
            date=timezone.localdate() - timedelta(days=1),
            title="Implemented attendance API client",
            defaults={
                "narrative": "Built Flutter service layer for time-in/out and progress display.",
                "status": Accomplishment.Status.PENDING,
            },
        )

        Evaluation.objects.update_or_create(
            placement=placement,
            defaults={
                "supervisor": supervisor,
                "technical_skills": 4,
                "communication": 4,
                "professionalism": 5,
                "teamwork": 4,
                "adaptability": 4,
                "comments": "Strong learner with consistent daily reporting.",
                "recommendation": "Recommended for continued engagement.",
            },
        )

        self.stdout.write(self.style.SUCCESS("Demo data ready."))
        self.stdout.write("Accounts:")
        self.stdout.write("  admin / Admin@12345")
        self.stdout.write("  coordinator / Coord@12345")
        self.stdout.write("  supervisor / Super@12345")
        self.stdout.write("  intern / Intern@12345")
