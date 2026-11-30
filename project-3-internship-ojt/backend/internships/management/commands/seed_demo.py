import random
from datetime import datetime, time, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from internships.models import (
    Accomplishment,
    AttendanceRecord,
    Evaluation,
    Notification,
    Organization,
    OrganizationSite,
    Placement,
    SupervisorAssignment,
)

User = get_user_model()


class Command(BaseCommand):
    help = "Seed demo users, organizations, placements, and sample submissions."

    def add_arguments(self, parser):
        parser.add_argument("--interns", type=int, default=30, help="Extra interns to generate (0 to skip).")
        parser.add_argument("--seed", type=int, default=2026, help="Random seed for repeatable data.")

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

        if options["interns"] > 0:
            with transaction.atomic():
                self._seed_bulk(options["interns"], random.Random(options["seed"]), coordinator)

        self.stdout.write(self.style.SUCCESS("Demo data ready."))
        self.stdout.write("Accounts:")
        self.stdout.write("  admin / Admin@12345")
        self.stdout.write("  coordinator / Coord@12345")
        self.stdout.write("  supervisor / Super@12345")
        self.stdout.write("  intern / Intern@12345")
        self.stdout.write("Bulk accounts (password for all: Demo@12345):")
        self.stdout.write("  supervisors: sup.<lastname>  e.g. sup.villanueva")
        self.stdout.write("  interns:     <firstname>.<lastname>  e.g. juan.delacruz")
        self._print_totals()

    # ------------------------------------------------------------------ bulk data

    BULK_PASSWORD = "Demo@12345"

    ORGANIZATIONS = [
        ("Acme Digital Solutions", "Quezon City", 14.6760, 121.0437),
        ("Metro Bank Philippines", "Makati City", 14.5547, 121.0244),
        ("St. Luke's Medical Center", "Quezon City", 14.6213, 121.0303),
        ("Globe Telecom Innovation Hub", "Taguig City", 14.5176, 121.0509),
        ("Ayala Land Corporate Office", "Makati City", 14.5530, 121.0230),
        ("DepEd Division Office - Manila", "Manila", 14.5995, 120.9842),
        ("Accenture Philippines", "Quezon City", 14.6507, 121.0495),
        ("SM Prime Holdings", "Pasay City", 14.5352, 120.9822),
        ("Jollibee Foods Corporation", "Pasig City", 14.5866, 121.0614),
        ("Department of Information and Communications Technology", "Quezon City", 14.6481, 121.0509),
    ]

    SUPERVISOR_NAMES = [
        ("Ramon", "Villanueva", "Engineering Manager"),
        ("Cynthia", "Alcantara", "HR Supervisor"),
        ("Benjamin", "Ocampo", "Department Head"),
        ("Lorna", "Pacheco", "IT Team Lead"),
        ("Dennis", "Magsaysay", "Operations Manager"),
        ("Grace", "Tan", "Senior Analyst"),
        ("Arnel", "Cabrera", "Project Manager"),
        ("Melissa", "Dizon", "Training Officer"),
        ("Fernando", "Lim", "Systems Administrator"),
        ("Rowena", "Abad", "Quality Assurance Lead"),
    ]

    INTERN_NAMES = [
        ("Juan", "Delacruz"), ("Maria", "Santos"), ("Jose", "Reyes"), ("Angela", "Garcia"),
        ("Miguel", "Bautista"), ("Patricia", "Mendoza"), ("Carlo", "Aquino"), ("Kristine", "Navarro"),
        ("Rafael", "Torres"), ("Jasmine", "Flores"), ("Daniel", "Ramirez"), ("Bianca", "Domingo"),
        ("Mark", "Salvador"), ("Sofia", "Castro"), ("Gabriel", "Pascual"), ("Hannah", "Lopez"),
        ("Joshua", "Soriano"), ("Nicole", "Manalo"), ("Christian", "Salazar"), ("Camille", "Deguzman"),
        ("Paolo", "Valdez"), ("Trisha", "Cortez"), ("Adrian", "Gonzales"), ("Erika", "Tolentino"),
        ("Kevin", "Ocampo"), ("Danica", "Rivera"), ("Vincent", "Aguilar"), ("Janine", "Serrano"),
        ("Ralph", "Mercado"), ("Andrea", "Pangilinan"), ("Lorenzo", "Arellano"), ("Bea", "Macaraeg"),
        ("Neil", "Espiritu"), ("Cathy", "Hernandez"), ("Jerome", "Lacson"), ("Rhea", "Sarmiento"),
        ("Dominic", "Evangelista"), ("Alyssa", "Marquez"), ("Gerald", "Dacanay"), ("Mika", "Buenaventura"),
    ]

    COURSES = [
        "BS Information Technology",
        "BS Computer Science",
        "BS Information Systems",
        "BS Business Administration",
        "BS Accountancy",
        "BS Nursing",
        "BS Education",
        "BS Hospitality Management",
    ]

    POSITIONS = {
        "BS Information Technology": "Software Development Intern",
        "BS Computer Science": "Application Developer Intern",
        "BS Information Systems": "Systems Analyst Intern",
        "BS Business Administration": "Business Operations Intern",
        "BS Accountancy": "Finance and Audit Intern",
        "BS Nursing": "Clinical Intern",
        "BS Education": "Teaching Assistant Intern",
        "BS Hospitality Management": "Guest Services Intern",
    }

    TASKS = {
        "BS Information Technology": [
            ("Developed REST endpoints", "Built and tested new API endpoints and wrote documentation for the team."),
            ("Fixed reported bugs", "Reproduced and fixed three reported UI bugs; verified on staging."),
            ("Code review and testing", "Reviewed pull requests and wrote unit tests for the billing module."),
            ("Database optimization", "Analyzed slow queries and added indexes to improve report load time."),
            ("Mobile screen implementation", "Implemented new Flutter screens based on the approved design."),
        ],
        "BS Computer Science": [
            ("Implemented search feature", "Built the search service and integrated it with the front end."),
            ("Algorithm optimization", "Refactored a slow routine, cutting processing time by 40 percent."),
            ("Data pipeline maintenance", "Monitored nightly jobs and fixed failing data imports."),
            ("Technical documentation", "Wrote architecture notes and onboarding guides for new developers."),
        ],
        "BS Information Systems": [
            ("Requirements gathering", "Interviewed users and documented process requirements."),
            ("Process flow diagrams", "Drafted flowcharts for the approval workflow."),
            ("User acceptance testing", "Ran UAT sessions and logged findings in the tracker."),
            ("Dashboard report", "Prepared weekly management dashboard in the BI tool."),
        ],
        "BS Business Administration": [
            ("Prepared sales reports", "Compiled weekly sales figures and presented trends to the team."),
            ("Customer follow-ups", "Handled client correspondence and updated the CRM records."),
            ("Inventory monitoring", "Reconciled stock counts and flagged discrepancies."),
            ("Meeting minutes", "Documented department meetings and tracked action items."),
        ],
        "BS Accountancy": [
            ("Reconciled accounts", "Reconciled bank statements against the general ledger."),
            ("Prepared vouchers", "Prepared and filed disbursement vouchers for review."),
            ("Assisted audit fieldwork", "Gathered supporting documents for the quarterly audit."),
            ("Tax schedule preparation", "Prepared withholding tax schedules for the month."),
        ],
        "BS Nursing": [
            ("Patient vitals monitoring", "Recorded vital signs and reported abnormal values to the nurse on duty."),
            ("Ward assistance", "Assisted nurses in medication rounds under supervision."),
            ("Patient education", "Provided discharge instructions to patients and families."),
            ("Charting", "Updated patient charts and endorsed notes to the next shift."),
        ],
        "BS Education": [
            ("Lesson preparation", "Prepared lesson plans and learning materials for Grade 8 classes."),
            ("Classroom observation", "Observed a master teacher and documented teaching strategies."),
            ("Checking of outputs", "Checked quizzes and recorded scores."),
            ("Remedial session", "Facilitated a remedial reading session for small groups."),
        ],
        "BS Hospitality Management": [
            ("Front desk operations", "Handled guest check-in and check-out and answered inquiries."),
            ("Event setup", "Assisted with banquet setup and guest seating."),
            ("Guest feedback", "Collected and summarized guest feedback forms."),
            ("Housekeeping coordination", "Coordinated room status updates with housekeeping."),
        ],
    }

    REJECT_ATTENDANCE_NOTES = [
        "Time-out does not match the company logbook. Please correct and resubmit.",
        "Location is outside the assigned site.",
        "No supervisor on site that day; please verify the date.",
    ]
    REJECT_ACCOMPLISHMENT_NOTES = [
        "Narrative is too short. Please describe what you accomplished in detail.",
        "Please attach supporting output or screenshots.",
    ]
    EVAL_COMMENTS = [
        "Shows initiative and learns quickly. Reliable with deadlines.",
        "Consistently professional and communicates clearly with the team.",
        "Good technical foundation; needs more confidence when presenting work.",
        "Dependable and punctual. Contributed meaningfully to the project.",
        "Adapts well to feedback and works well with different people.",
    ]
    EVAL_RECOMMENDATIONS = [
        "Highly recommended for employment after graduation.",
        "Recommended for continued engagement.",
        "Recommended with minor development areas noted above.",
    ]

    def _seed_bulk(self, intern_count, rng, coordinator):
        today = timezone.localdate()

        # Organizations, sites, supervisors
        orgs = []
        for name, city, lat, lng in self.ORGANIZATIONS:
            org, _ = Organization.objects.get_or_create(
                name=name,
                defaults={
                    "address": f"{city}, Metro Manila",
                    "contact_person": "Human Resources",
                    "contact_email": "hr@" + "".join(c for c in name.lower() if c.isalnum())[:14] + ".ph",
                    "contact_phone": f"02{rng.randint(7000000, 8999999)}",
                    "website": "https://example.com",
                },
            )
            site, _ = OrganizationSite.objects.get_or_create(
                organization=org,
                name="Main Office",
                defaults={"address": f"{city} Business District", "city": city},
            )
            orgs.append((org, site, lat, lng))

        supervisors = []
        for index, (first, last, _title) in enumerate(self.SUPERVISOR_NAMES):
            user, created = User.objects.get_or_create(
                username=f"sup.{last.lower()}",
                defaults={
                    "first_name": first,
                    "last_name": last,
                    "email": f"{first.lower()}.{last.lower()}@partner.ph",
                    "role": User.Role.SUPERVISOR,
                    "phone": f"0918{rng.randint(1000000, 9999999)}",
                },
            )
            if created:
                user.set_password(self.BULK_PASSWORD)
                user.save()
            org, site, _lat, _lng = orgs[index % len(orgs)]
            SupervisorAssignment.objects.get_or_create(
                organization=org,
                supervisor=user,
                defaults={"site": site, "is_primary": True},
            )
            supervisors.append((user, org))
        org_supervisors = {}
        for sup, org in supervisors:
            org_supervisors.setdefault(org.id, []).append(sup)

        # Interns and placements
        created_placements = 0
        for index in range(min(intern_count, len(self.INTERN_NAMES))):
            first, last = self.INTERN_NAMES[index]
            course = self.COURSES[index % len(self.COURSES)]
            intern, created = User.objects.get_or_create(
                username=f"{first}.{last}".lower(),
                defaults={
                    "first_name": first,
                    "last_name": last,
                    "email": f"{first.lower()}.{last.lower()}@student.edu",
                    "role": User.Role.INTERN,
                    "student_id": f"2022-{index + 200:05d}",
                    "course": course,
                    "year_level": rng.choice(["3rd Year", "4th Year"]),
                    "phone": f"0917{rng.randint(1000000, 9999999)}",
                },
            )
            if created:
                intern.set_password(self.BULK_PASSWORD)
                intern.save()
            if Placement.objects.filter(intern=intern).exists():
                continue

            org, site, lat, lng = orgs[index % len(orgs)]
            candidates = org_supervisors.get(org.id) or [s for s, _o in supervisors]
            supervisor = candidates[index % len(candidates)]

            # Mix of placement states: mostly active, some completed/pending/terminated.
            roll = rng.random()
            if roll < 0.68:
                status = Placement.Status.ACTIVE
                required = Decimal(rng.choice(["240.00", "300.00", "486.00"]))
                start = today - timedelta(days=rng.randint(21, 75))
                end = None
            elif roll < 0.84:
                status = Placement.Status.COMPLETED
                required = Decimal("240.00")
                start = today - timedelta(days=rng.randint(70, 110))
                end = start + timedelta(days=rng.randint(40, 55))
            elif roll < 0.94:
                status = Placement.Status.PENDING
                required = Decimal("486.00")
                start = today + timedelta(days=rng.randint(5, 25))
                end = None
            else:
                status = Placement.Status.TERMINATED
                required = Decimal("486.00")
                start = today - timedelta(days=rng.randint(40, 60))
                end = start + timedelta(days=rng.randint(10, 20))

            placement = Placement.objects.create(
                intern=intern,
                organization=org,
                site=site,
                supervisor=supervisor,
                required_hours=required,
                start_date=start,
                end_date=end,
                status=status,
                position_title=self.POSITIONS[course],
                notes=f"Assigned to the {rng.choice(['IT', 'Operations', 'Finance', 'HR', 'Customer Service'])} team.",
            )
            created_placements += 1
            if status != Placement.Status.PENDING:
                self._seed_activity(placement, course, lat, lng, today, rng)
            self._seed_notifications(placement, rng)
            if status == Placement.Status.COMPLETED or (
                status == Placement.Status.ACTIVE and rng.random() < 0.3
            ):
                self._seed_evaluation(placement, rng)

        # Some notifications for staff
        for user in (coordinator, *[s for s, _o in supervisors]):
            for title, message in (
                ("Pending attendance to review", "Interns submitted attendance records waiting for validation."),
                ("Accomplishment reports pending", "New daily accomplishment reports await your review."),
            ):
                Notification.objects.get_or_create(user=user, title=title, defaults={"message": message})

        self.stdout.write(self.style.SUCCESS(f"Created {created_placements} new placements."))

    def _seed_activity(self, placement, course, lat, lng, today, rng):
        """Weekday attendance + accomplishments with realistic review states."""
        last_day = min(placement.end_date or today, today)
        day = placement.start_date
        validated = Decimal("0.00")
        tasks = self.TASKS[course]
        attendance_rows = []
        accomplishment_rows = []

        while day <= last_day:
            if day.weekday() < 5 and rng.random() > 0.08:  # ~8% unexcused absences
                time_in = timezone.make_aware(
                    datetime.combine(day, time(8, 0)) + timedelta(minutes=rng.randint(-15, 75))
                )
                time_out = timezone.make_aware(
                    datetime.combine(day, time(17, 0)) + timedelta(minutes=rng.randint(-30, 60))
                )
                age = (today - day).days
                roll = rng.random()
                if age > 5:
                    status = (
                        AttendanceRecord.Status.APPROVED if roll < 0.9
                        else AttendanceRecord.Status.REJECTED if roll < 0.96
                        else AttendanceRecord.Status.PENDING
                    )
                else:
                    status = (
                        AttendanceRecord.Status.PENDING if roll < 0.7
                        else AttendanceRecord.Status.APPROVED
                    )
                if placement.status == Placement.Status.COMPLETED:
                    status = AttendanceRecord.Status.APPROVED
                record = AttendanceRecord(
                    placement=placement,
                    date=day,
                    time_in=time_in,
                    time_out=time_out,
                    latitude=Decimal(str(round(lat + rng.uniform(-0.0004, 0.0004), 6))),
                    longitude=Decimal(str(round(lng + rng.uniform(-0.0004, 0.0004), 6))),
                    location_label=placement.organization.name,
                    notes="Regular shift" if rng.random() < 0.8 else "Worked on urgent deliverable",
                    status=status,
                )
                if status != AttendanceRecord.Status.PENDING:
                    record.reviewed_by = placement.supervisor
                    record.reviewed_at = time_out + timedelta(hours=rng.randint(2, 30))
                    if status == AttendanceRecord.Status.REJECTED:
                        record.review_notes = rng.choice(self.REJECT_ATTENDANCE_NOTES)
                record.save()
                attendance_rows.append(record)
                if status == AttendanceRecord.Status.APPROVED:
                    validated += record.hours
                    if validated >= placement.required_hours and placement.status == Placement.Status.COMPLETED:
                        break

                if rng.random() < 0.78:
                    title, narrative = rng.choice(tasks)
                    a_roll = rng.random()
                    if age > 5:
                        a_status = (
                            Accomplishment.Status.APPROVED if a_roll < 0.88
                            else Accomplishment.Status.REJECTED if a_roll < 0.94
                            else Accomplishment.Status.PENDING
                        )
                    else:
                        a_status = (
                            Accomplishment.Status.PENDING if a_roll < 0.75
                            else Accomplishment.Status.APPROVED
                        )
                    if placement.status == Placement.Status.COMPLETED:
                        a_status = Accomplishment.Status.APPROVED
                    accomplishment = Accomplishment(
                        placement=placement,
                        date=day,
                        title=title,
                        narrative=narrative,
                        status=a_status,
                    )
                    if a_status != Accomplishment.Status.PENDING:
                        accomplishment.reviewed_by = placement.supervisor
                        accomplishment.reviewed_at = time_out + timedelta(hours=rng.randint(3, 40))
                        if a_status == Accomplishment.Status.REJECTED:
                            accomplishment.review_notes = rng.choice(self.REJECT_ACCOMPLISHMENT_NOTES)
                    accomplishment.save()
                    accomplishment_rows.append(accomplishment)
            day += timedelta(days=1)

    def _seed_evaluation(self, placement, rng):
        scores = {
            name: rng.choices([3, 4, 5], weights=[2, 5, 4])[0]
            for name in ("technical_skills", "communication", "professionalism", "teamwork", "adaptability")
        }
        Evaluation.objects.update_or_create(
            placement=placement,
            defaults={
                "supervisor": placement.supervisor,
                **scores,
                "comments": rng.choice(self.EVAL_COMMENTS),
                "recommendation": rng.choice(self.EVAL_RECOMMENDATIONS),
            },
        )

    def _seed_notifications(self, placement, rng):
        intern = placement.intern
        Notification.objects.create(
            user=intern,
            title="Placement confirmed",
            message=f"You were placed at {placement.organization.name} as {placement.position_title}.",
            is_read=True,
        )
        approved = placement.attendance_records.filter(status=AttendanceRecord.Status.APPROVED).count()
        if approved:
            Notification.objects.create(
                user=intern,
                title="Attendance validated",
                message=f"{approved} of your attendance records were validated by your supervisor.",
                is_read=rng.random() < 0.5,
            )
        rejected = placement.attendance_records.filter(status=AttendanceRecord.Status.REJECTED).first()
        if rejected:
            Notification.objects.create(
                user=intern,
                title="Attendance rejected",
                message=f"Your attendance for {rejected.date:%b %d} was rejected: {rejected.review_notes}",
                is_read=rng.random() < 0.3,
            )
        pending = placement.attendance_records.filter(status=AttendanceRecord.Status.PENDING).count()
        if pending:
            Notification.objects.create(
                user=placement.supervisor,
                title=f"{pending} attendance record(s) to review",
                message=f"{intern.get_full_name()} has attendance waiting for validation.",
                is_read=rng.random() < 0.3,
            )

    def _print_totals(self):
        self.stdout.write("")
        self.stdout.write("Database totals:")
        self.stdout.write(f"  Users: {User.objects.count()}")
        self.stdout.write(f"  Organizations: {Organization.objects.count()}")
        self.stdout.write(f"  Placements: {Placement.objects.count()}")
        self.stdout.write(f"  Attendance records: {AttendanceRecord.objects.count()}")
        self.stdout.write(f"  Accomplishments: {Accomplishment.objects.count()}")
        self.stdout.write(f"  Evaluations: {Evaluation.objects.count()}")
        self.stdout.write(f"  Notifications: {Notification.objects.count()}")
