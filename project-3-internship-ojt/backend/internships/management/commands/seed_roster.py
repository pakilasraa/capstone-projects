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

# Realistic Filipino demo roster: 3 supervisors × 10 interns = 30.
SUPERVISORS = [
    {
        "username": "supervisor",
        "email": "marco.santos@acmedigital.ph",
        "first_name": "Marco",
        "last_name": "Santos",
        "phone": "09171234001",
        "password": "Super@12345",
    },
    {
        "username": "supervisor2",
        "email": "elaine.cruz@nexahealth.ph",
        "first_name": "Elaine",
        "last_name": "Cruz",
        "phone": "09171234002",
        "password": "Super@12345",
    },
    {
        "username": "supervisor3",
        "email": "jonas.lim@greenfieldbank.ph",
        "first_name": "Jonas",
        "last_name": "Lim",
        "phone": "09171234003",
        "password": "Super@12345",
    },
]

ORGANIZATIONS = [
    {
        "name": "Acme Digital Solutions",
        "address": "12 Innovation Drive, Quezon City",
        "contact_person": "Marco Santos",
        "contact_email": "hr@acmedigital.ph",
        "contact_phone": "028123456",
        "website": "https://example.com/acme",
        "site_name": "QC Headquarters",
        "site_address": "12 Innovation Drive",
        "site_city": "Quezon City",
        "lat": Decimal("14.676000"),
        "lng": Decimal("121.043700"),
        "location_label": "Acme QC HQ",
    },
    {
        "name": "Nexa Health Systems",
        "address": "88 Ortigas Avenue, Pasig City",
        "contact_person": "Elaine Cruz",
        "contact_email": "careers@nexahealth.ph",
        "contact_phone": "028765432",
        "website": "https://example.com/nexa",
        "site_name": "Ortigas Hub",
        "site_address": "88 Ortigas Avenue",
        "site_city": "Pasig City",
        "lat": Decimal("14.586500"),
        "lng": Decimal("121.061400"),
        "location_label": "Nexa Ortigas",
    },
    {
        "name": "Greenfield Community Bank",
        "address": "5 Ayala Avenue, Makati City",
        "contact_person": "Jonas Lim",
        "contact_email": "ojt@greenfieldbank.ph",
        "contact_phone": "028998877",
        "website": "https://example.com/greenfield",
        "site_name": "Makati Branch Support",
        "site_address": "5 Ayala Avenue",
        "site_city": "Makati City",
        "lat": Decimal("14.554700"),
        "lng": Decimal("121.024400"),
        "location_label": "Greenfield Makati",
    },
]

# 30 interns: index 0–9 → supervisor 0, 10–19 → supervisor 1, 20–29 → supervisor 2
INTERNS = [
    # Batch A — Acme Digital (supervisor)
    ("intern", "Ana", "Dela Cruz", "2022-00123", "BS Information Technology"),
    ("intern02", "Miguel", "Reyes", "2022-00124", "BS Computer Science"),
    ("intern03", "Sofia", "Garcia", "2022-00125", "BS Information Systems"),
    ("intern04", "Carlo", "Mendoza", "2022-00126", "BS Information Technology"),
    ("intern05", "Isabel", "Torres", "2022-00127", "BS Computer Engineering"),
    ("intern06", "Paolo", "Villanueva", "2022-00128", "BS Information Technology"),
    ("intern07", "Katrina", "Ramos", "2022-00129", "BS Computer Science"),
    ("intern08", "Diego", "Fernandez", "2022-00130", "BS Information Systems"),
    ("intern09", "Lara", "Gonzales", "2022-00131", "BS Information Technology"),
    ("intern10", "Nathan", "Aquino", "2022-00132", "BS Computer Science"),
    # Batch B — Nexa Health (supervisor2)
    ("intern11", "Bea", "Salazar", "2022-00133", "BS Information Technology"),
    ("intern12", "Enzo", "Navarro", "2022-00134", "BS Information Systems"),
    ("intern13", "Camille", "Domingo", "2022-00135", "BS Computer Science"),
    ("intern14", "Ryan", "Castillo", "2022-00136", "BS Information Technology"),
    ("intern15", "Patricia", "Lopez", "2022-00137", "BS Computer Engineering"),
    ("intern16", "Gabriel", "Santiago", "2022-00138", "BS Information Technology"),
    ("intern17", "Andrea", "Morales", "2022-00139", "BS Computer Science"),
    ("intern18", "Francis", "Pascual", "2022-00140", "BS Information Systems"),
    ("intern19", "Julia", "Rivera", "2022-00141", "BS Information Technology"),
    ("intern20", "Mark", "Alonzo", "2022-00142", "BS Computer Science"),
    # Batch C — Greenfield Bank (supervisor3)
    ("intern21", "Nicole", "Bautista", "2022-00143", "BS Information Technology"),
    ("intern22", "Adrian", "Cruz", "2022-00144", "BS Information Systems"),
    ("intern23", "Hannah", "Ocampo", "2022-00145", "BS Computer Science"),
    ("intern24", "Leo", "Gutierrez", "2022-00146", "BS Information Technology"),
    ("intern25", "Mia", "Herrera", "2022-00147", "BS Computer Engineering"),
    ("intern26", "Vincent", "Dizon", "2022-00148", "BS Information Technology"),
    ("intern27", "Chloe", "Mercado", "2022-00149", "BS Computer Science"),
    ("intern28", "Justin", "Padilla", "2022-00150", "BS Information Systems"),
    ("intern29", "Ella", "Rosales", "2022-00151", "BS Information Technology"),
    ("intern30", "Sean", "Valdez", "2022-00152", "BS Computer Science"),
]

POSITIONS = [
    "Software Development Intern",
    "QA / Testing Intern",
    "Web Development Intern",
    "IT Support Intern",
    "Data Analytics Intern",
    "UI/UX Design Intern",
    "Network Support Intern",
    "Business Systems Intern",
    "Mobile App Intern",
    "Cybersecurity Intern",
]

ACCOMPLISHMENT_TEMPLATES = [
    (
        "Documented daily sprint tasks",
        "Logged assigned tickets, blockers, and completed stories for the mentor review.",
    ),
    (
        "Assisted with user acceptance testing",
        "Executed test cases, captured screenshots, and filed defects in the tracker.",
    ),
    (
        "Updated intern progress report",
        "Summarized validated hours, pending reviews, and learning outcomes for the week.",
    ),
    (
        "Supported production checklist",
        "Helped verify deployment steps and updated the team runbook with mentor guidance.",
    ),
]


class Command(BaseCommand):
    help = (
        "Seed realistic demo data: admin/coordinator, 3 supervisors, 30 interns "
        "(10 placements each), orgs, attendance, accomplishments, and sample evaluations."
    )

    def handle(self, *args, **options):
        now = timezone.now()
        today = timezone.localdate()

        admin = self._upsert_user(
            username="admin",
            password="Admin@12345",
            email="admin@university.edu",
            role=User.Role.ADMIN,
            first_name="System",
            last_name="Admin",
            is_staff=True,
            is_superuser=True,
        )
        coordinator = self._upsert_user(
            username="coordinator",
            password="Coord@12345",
            email="coordinator@university.edu",
            role=User.Role.COORDINATOR,
            first_name="Carla",
            last_name="Reyes",
            is_staff=True,
        )

        supervisors = []
        for spec in SUPERVISORS:
            user = self._upsert_user(
                username=spec["username"],
                password=spec["password"],
                email=spec["email"],
                role=User.Role.SUPERVISOR,
                first_name=spec["first_name"],
                last_name=spec["last_name"],
                phone=spec["phone"],
            )
            supervisors.append(user)

        orgs = []
        sites = []
        for idx, org_spec in enumerate(ORGANIZATIONS):
            org, _ = Organization.objects.get_or_create(
                name=org_spec["name"],
                defaults={
                    "address": org_spec["address"],
                    "contact_person": org_spec["contact_person"],
                    "contact_email": org_spec["contact_email"],
                    "contact_phone": org_spec["contact_phone"],
                    "website": org_spec["website"],
                },
            )
            site, _ = OrganizationSite.objects.get_or_create(
                organization=org,
                name=org_spec["site_name"],
                defaults={
                    "address": org_spec["site_address"],
                    "city": org_spec["site_city"],
                },
            )
            SupervisorAssignment.objects.get_or_create(
                organization=org,
                supervisor=supervisors[idx],
                defaults={"site": site, "is_primary": True},
            )
            orgs.append(org)
            sites.append(site)

        intern_users = []
        for i, (username, first, last, student_id, course) in enumerate(INTERNS):
            phone_suffix = f"{i + 1:03d}"
            user = self._upsert_user(
                username=username,
                password="Intern@12345",
                email=f"{username}@student.edu",
                role=User.Role.INTERN,
                first_name=first,
                last_name=last,
                student_id=student_id,
                course=course,
                year_level="4th Year",
                phone=f"0918{phone_suffix}4567"[:11],
            )
            intern_users.append(user)

        placements_created = 0
        attendance_created = 0
        accomplishments_created = 0
        evaluations_created = 0

        for i, intern in enumerate(intern_users):
            team = i // 10  # 0, 1, or 2
            supervisor = supervisors[team]
            org = orgs[team]
            site = sites[team]
            org_spec = ORGANIZATIONS[team]
            slot = i % 10

            start_date = today - timedelta(days=21 + slot)
            placement, created = Placement.objects.get_or_create(
                intern=intern,
                organization=org,
                defaults={
                    "site": site,
                    "supervisor": supervisor,
                    "required_hours": Decimal("486.00"),
                    "start_date": start_date,
                    "status": Placement.Status.ACTIVE,
                    "position_title": POSITIONS[slot],
                    "notes": f"Assigned to {supervisor.get_full_name()} at {org.name}.",
                },
            )
            # Keep supervisor/site aligned if the placement already existed.
            changed = False
            if placement.supervisor_id != supervisor.id:
                placement.supervisor = supervisor
                changed = True
            if placement.site_id != site.id:
                placement.site = site
                changed = True
            if not placement.position_title:
                placement.position_title = POSITIONS[slot]
                changed = True
            if changed:
                placement.save()
            if created:
                placements_created += 1

            # Varied attendance: older days approved, newest pending.
            for offset in range(1, 6):
                day = today - timedelta(days=offset)
                if day < placement.start_date:
                    continue
                # Skip weekends for realism.
                if day.weekday() >= 5:
                    continue
                time_in = timezone.make_aware(datetime.combine(day, time(8, 15 + (slot % 3) * 5)))
                time_out = timezone.make_aware(datetime.combine(day, time(17, 0 + (slot % 2) * 15)))
                record, att_created = AttendanceRecord.objects.get_or_create(
                    placement=placement,
                    date=day,
                    defaults={
                        "time_in": time_in,
                        "time_out": time_out,
                        "latitude": org_spec["lat"],
                        "longitude": org_spec["lng"],
                        "location_label": org_spec["location_label"],
                        "notes": "Regular OJT shift",
                    },
                )
                if att_created:
                    attendance_created += 1
                    if offset == 1:
                        record.status = AttendanceRecord.Status.PENDING
                    elif offset == 2 and slot % 7 == 0:
                        record.status = AttendanceRecord.Status.REJECTED
                        record.reviewed_by = supervisor
                        record.reviewed_at = now
                        record.review_notes = "Incomplete time-out notes; please resubmit."
                    else:
                        record.status = AttendanceRecord.Status.APPROVED
                        record.reviewed_by = supervisor
                        record.reviewed_at = now
                    record.save()

            title, narrative = ACCOMPLISHMENT_TEMPLATES[slot % len(ACCOMPLISHMENT_TEMPLATES)]
            unique_title = f"{title} ({intern.username})"
            accomplishment, acc_created = Accomplishment.objects.get_or_create(
                placement=placement,
                title=unique_title,
                defaults={
                    "date": today - timedelta(days=1 if slot % 2 == 0 else 2),
                    "narrative": narrative,
                    "status": (
                        Accomplishment.Status.PENDING
                        if slot % 3 == 0
                        else Accomplishment.Status.APPROVED
                    ),
                },
            )
            if acc_created:
                accomplishments_created += 1
                if accomplishment.status == Accomplishment.Status.APPROVED:
                    accomplishment.reviewed_by = supervisor
                    accomplishment.reviewed_at = now
                    accomplishment.save(
                        update_fields=["reviewed_by", "reviewed_at", "status"]
                    )

            # One sample evaluation per supervisor (first intern in each batch).
            if slot == 0:
                _, eval_created = Evaluation.objects.update_or_create(
                    placement=placement,
                    defaults={
                        "supervisor": supervisor,
                        "technical_skills": 4,
                        "communication": 4,
                        "professionalism": 5,
                        "teamwork": 4,
                        "adaptability": 4,
                        "comments": (
                            f"{intern.get_full_name()} shows consistent reporting and "
                            "strong willingness to learn."
                        ),
                        "recommendation": "Recommended for continued engagement.",
                    },
                )
                if eval_created:
                    evaluations_created += 1

        self.stdout.write(self.style.SUCCESS("Realistic demo data ready."))
        self.stdout.write(
            f"  Supervisors: {len(supervisors)} | Interns: {len(intern_users)} "
            f"| Orgs: {len(orgs)}"
        )
        self.stdout.write(
            f"  New this run — placements: {placements_created}, "
            f"attendance: {attendance_created}, accomplishments: {accomplishments_created}, "
            f"evaluations: {evaluations_created}"
        )
        self.stdout.write("")
        self.stdout.write("Login accounts:")
        self.stdout.write(f"  admin / Admin@12345  (id={admin.id})")
        self.stdout.write(f"  coordinator / Coord@12345  (id={coordinator.id})")
        self.stdout.write("  supervisor / Super@12345   → 10 Acme interns (intern … intern10)")
        self.stdout.write("  supervisor2 / Super@12345  → 10 Nexa interns (intern11 … intern20)")
        self.stdout.write("  supervisor3 / Super@12345  → 10 Greenfield interns (intern21 … intern30)")
        self.stdout.write("  intern … intern30 / Intern@12345")

    def _upsert_user(self, *, username, password, role, email="", **extra):
        defaults = {"email": email, "role": role, **extra}
        user, created = User.objects.get_or_create(username=username, defaults=defaults)
        user.email = email or user.email
        user.role = role
        for key, value in extra.items():
            setattr(user, key, value)
        user.set_password(password)
        user.save()
        return user
