"""Fill the database with representative demo data for the end-to-end demonstration.

Usage:
    python manage.py seed_demo               # add demo accounts, catalog and ~120 requests
    python manage.py seed_demo --requests 200
    python manage.py seed_demo --reset       # remove previously seeded requests, then seed again

Requests are created through the real workflow functions (submit, assign, change
status, release), so history, notifications, release records and reports look
exactly like data entered through the app. Timestamps are then spread over the
last several months so the office dashboard charts have something to show.
"""

import random
import re
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import StudentProfile
from catalog.models import DocumentRequirement, DocumentType
from docrequests import workflow
from docrequests.models import (
    DocumentRequest,
    ReleaseRecord,
    RequestAttachment,
    WorkflowEvent,
)
from notifications.models import Notification

User = get_user_model()

DEMO_PASSWORD = "Request-pass-123"

ADMINS = [
    ("admin.demo", "Rosario", "Villanueva"),
    ("registrar", "Eduardo", "Mercado"),
]

RECORDS_STAFF = [
    ("records.maria", "Maria", "Fernandez"),
    ("records.jose", "Jose", "Ramos"),
    ("records.liza", "Liza", "Castillo"),
]

PROGRAMS = [
    "BS Information Technology",
    "BS Computer Science",
    "BS Accountancy",
    "BS Business Administration",
    "BS Nursing",
    "BS Education",
    "BS Civil Engineering",
    "BS Psychology",
    "BS Hospitality Management",
]

YEAR_LEVELS = ["1st Year", "2nd Year", "3rd Year", "4th Year", "Graduate"]

STUDENT_NAMES = [
    ("Juan", "Dela Cruz"), ("Maria", "Santos"), ("Jose", "Reyes"), ("Angela", "Garcia"),
    ("Miguel", "Bautista"), ("Patricia", "Mendoza"), ("Carlo", "Aquino"), ("Kristine", "Navarro"),
    ("Rafael", "Torres"), ("Jasmine", "Flores"), ("Daniel", "Ramirez"), ("Bianca", "Domingo"),
    ("Mark", "Villanueva"), ("Sofia", "Castro"), ("Gabriel", "Pascual"), ("Hannah", "Lopez"),
    ("Joshua", "Soriano"), ("Nicole", "Manalo"), ("Christian", "Salazar"), ("Camille", "De Guzman"),
    ("Paolo", "Valdez"), ("Trisha", "Cortez"), ("Adrian", "Gonzales"), ("Erika", "Tolentino"),
    ("Kevin", "Ocampo"), ("Danica", "Rivera"), ("Vincent", "Aguilar"), ("Janine", "Serrano"),
    ("Ralph", "Mercado"), ("Andrea", "Pangilinan"),
]

# Extra catalog entries beyond the COE / COG / TOR created by migration 0002.
EXTRA_DOCUMENT_TYPES = [
    {
        "code": "GMC",
        "name": "Certificate of Good Moral Character",
        "description": "Certifies that the student has no pending disciplinary case.",
        "guidelines": (
            "Needed for job applications and transfers. "
            "Processing takes 2 to 3 working days after the office verifies your standing."
        ),
        "requirements": [
            ("Valid school ID", True, 1),
            ("Clearance from the Student Affairs Office", True, 2),
        ],
    },
    {
        "code": "CGR",
        "name": "Certificate of Graduation",
        "description": "Confirms that the student completed the degree program.",
        "guidelines": "Only graduates with a cleared account may request this document.",
        "requirements": [
            ("Valid school ID or government-issued ID", True, 1),
            ("Cleared account slip", True, 2),
        ],
    },
    {
        "code": "DIP",
        "name": "Diploma (Certified True Copy)",
        "description": "A certified true copy of the student's diploma.",
        "guidelines": "Bring the original diploma when claiming the certified copy.",
        "requirements": [
            ("Valid government-issued ID", True, 1),
            ("Copy of the original diploma", True, 2),
        ],
    },
    {
        "code": "HDC",
        "name": "Honorable Dismissal / Transfer Credentials",
        "description": "Transfer credentials for students moving to another school.",
        "guidelines": "State the receiving school in the purpose of the request.",
        "requirements": [
            ("Valid school ID", True, 1),
            ("Admission letter from the receiving school", True, 2),
            ("Cleared account slip", False, 3),
        ],
    },
]

# Weighted share of requests that end in each status.
STATUS_WEIGHTS = [
    (DocumentRequest.Status.SUBMITTED, 12),
    (DocumentRequest.Status.UNDER_VERIFICATION, 14),
    (DocumentRequest.Status.FOR_PROCESSING, 14),
    (DocumentRequest.Status.READY_FOR_RELEASE, 10),
    (DocumentRequest.Status.RELEASED, 40),
    (DocumentRequest.Status.REJECTED, 10),
]

# Weighted share per document type code.
TYPE_WEIGHTS = {
    "COE": 28, "COG": 22, "TOR": 16, "GMC": 14, "CGR": 8, "DIP": 6, "HDC": 6,
}

PURPOSES = {
    "COE": [
        "Scholarship renewal requirement for this semester.",
        "Needed for a government ID application (SSS / PhilHealth).",
        "Submission to my part-time employer as proof of enrollment.",
        "Bank requirement for opening a student account.",
        "Requirement for the DOST scholarship application.",
    ],
    "COG": [
        "Grades for the first semester, school year 2025-2026, for a scholarship.",
        "Requirement for a student-assistant application.",
        "Grades for the second semester needed by my sponsor.",
        "Needed to apply for the Dean's List recognition.",
        "Requirement for an internship application.",
    ],
    "TOR": [
        "Transfer to another university for graduate studies.",
        "Employment abroad documentary requirement.",
        "Application for a board examination.",
        "Requested by my employer for credential verification.",
        "Application for a master's degree program.",
    ],
    "GMC": [
        "Job application requirement.",
        "Needed for a scholarship application.",
        "Requirement for on-the-job training placement.",
        "Application for a student organization officer position.",
    ],
    "CGR": [
        "Employment requirement; awaiting release of the diploma.",
        "Needed for board examination registration.",
        "Visa application supporting document.",
    ],
    "DIP": [
        "Needed for a job application abroad.",
        "Lost the original copy; need a certified true copy for employment.",
        "Requirement for credential evaluation.",
    ],
    "HDC": [
        "Transferring to another school next semester.",
        "Moving to another city; transferring to a partner school.",
        "Shifting programs in another university.",
    ],
}

REJECTION_REASONS = [
    "The uploaded ID is blurry and unreadable. Please submit a new request with a clear photo.",
    "Clearance is incomplete. Settle your pending account at the cashier first.",
    "The requested term is not stated in the purpose. Please resubmit with the school year and term.",
    "Duplicate of an earlier request that is already being processed.",
    "Unable to verify enrollment status. Please visit the records office.",
]

AUTHORIZED_REPS = [
    "Elena Dela Cruz (mother)", "Ricardo Santos (father)", "Teresita Reyes (guardian)",
    "Armando Garcia (father)", "Luz Mendoza (mother)",
]

PICKUP_INSTRUCTIONS = [
    "Claim at the Records Office window 3. Bring a valid ID.",
    "Claim between 9:00 AM and 4:00 PM, Monday to Friday.",
    "Present the claim stub sent to your email.",
    "Bring the original school ID when claiming.",
]

VERIFY_NOTES = ["", "Documents checked.", "Student record found.", "Reviewing supporting files."]
PROCESS_NOTES = ["", "Document is being prepared.", "Sent to the registrar for signature."]
READY_NOTES = ["", "Signed and sealed.", "Ready for pickup at the records office."]


def minimal_pdf(title):
    """Tiny but valid single-page PDF so downloaded attachments open normally."""
    safe = re.sub(r"[^A-Za-z0-9 .,:-]", "", title)[:80]
    stream = f"BT /F1 14 Tf 72 720 Td ({safe}) Tj ET"
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        "/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = "%PDF-1.4\n"
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{number} 0 obj\n{body}\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n"
    for offset in offsets:
        out += f"{offset:010d} 00000 n \n"
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n"
    return out.encode("latin-1")


class Command(BaseCommand):
    help = "Seed demo accounts, catalog entries, and many realistic document requests."

    def add_arguments(self, parser):
        parser.add_argument("--requests", type=int, default=120, help="How many requests to create.")
        parser.add_argument("--students", type=int, default=len(STUDENT_NAMES))
        parser.add_argument("--months", type=int, default=6, help="Spread submissions over N months.")
        parser.add_argument("--reset", action="store_true", help="Delete previously seeded requests first.")
        parser.add_argument("--seed", type=int, default=2026, help="Random seed for repeatable data.")

    def handle(self, *args, **options):
        self.rng = random.Random(options["seed"])
        admins = self._create_staff(ADMINS, User.Role.ADMINISTRATOR)
        staff = self._create_staff(RECORDS_STAFF, User.Role.RECORDS_PERSONNEL)
        students = self._create_students(min(options["students"], len(STUDENT_NAMES)))
        self._create_document_types()

        if options["reset"]:
            self._reset_requests(students)

        already = DocumentRequest.objects.filter(student__in=students).count()
        if already and not options["reset"]:
            self.stdout.write(
                self.style.WARNING(
                    f"{already} seeded requests already exist. Use --reset to rebuild them."
                )
            )
            self._print_summary()
            return

        types = {t.code: t for t in DocumentType.objects.filter(is_active=True)}
        codes = [code for code in TYPE_WEIGHTS if code in types]
        now = timezone.now()
        window = timedelta(days=30 * options["months"])

        created = 0
        for index in range(options["requests"]):
            student = self.rng.choice(students)
            code = self.rng.choices(codes, weights=[TYPE_WEIGHTS[c] for c in codes])[0]
            target = self.rng.choices(
                [s for s, _ in STATUS_WEIGHTS], weights=[w for _, w in STATUS_WEIGHTS]
            )[0]
            # Spread oldest -> newest evenly with some jitter.
            fraction = (index + self.rng.random()) / options["requests"]
            submitted_at = now - window + window * fraction
            # Requests that are still open should be recent.
            if target in {
                DocumentRequest.Status.SUBMITTED,
                DocumentRequest.Status.UNDER_VERIFICATION,
                DocumentRequest.Status.FOR_PROCESSING,
                DocumentRequest.Status.READY_FOR_RELEASE,
            }:
                submitted_at = now - timedelta(
                    days=self.rng.uniform(0.2, 12), hours=self.rng.uniform(0, 8)
                )
            with transaction.atomic():
                self._build_request(student, types[code], target, submitted_at, admins, staff, now)
            created += 1

        self.stdout.write(self.style.SUCCESS(f"Created {created} document requests."))
        self._print_summary()
        self.stdout.write("")
        self.stdout.write(f"Demo password for every seeded account: {DEMO_PASSWORD}")
        self.stdout.write("  Administrators: " + ", ".join(u for u, *_ in ADMINS))
        self.stdout.write("  Records staff:  " + ", ".join(u for u, *_ in RECORDS_STAFF))
        self.stdout.write("  Students:       " + ", ".join(s.username for s in students[:5]) + ", ...")

    # ------------------------------------------------------------------ accounts

    def _create_staff(self, rows, role):
        users = []
        for username, first, last in rows:
            user, _ = User.objects.get_or_create(
                username=username,
                defaults={
                    "first_name": first,
                    "last_name": last,
                    "email": f"{username}@university.edu",
                    "role": role,
                    "is_staff": role == User.Role.ADMINISTRATOR,
                },
            )
            user.role = role
            user.first_name, user.last_name = first, last
            user.set_password(DEMO_PASSWORD)
            user.save()
            users.append(user)
        return users

    def _create_students(self, count):
        students = []
        for index, (first, last) in enumerate(STUDENT_NAMES[:count], start=1):
            username = f"{first}.{last}".lower().replace(" ", "")
            user, _ = User.objects.get_or_create(
                username=username,
                defaults={
                    "first_name": first,
                    "last_name": last,
                    "email": f"{username}@student.university.edu",
                    "role": User.Role.STUDENT,
                },
            )
            user.role = User.Role.STUDENT
            user.set_password(DEMO_PASSWORD)
            user.save()
            StudentProfile.objects.update_or_create(
                user=user,
                defaults={
                    "student_number": f"2023-{index:05d}",
                    "program": PROGRAMS[(index - 1) % len(PROGRAMS)],
                    "year_level": YEAR_LEVELS[(index - 1) % len(YEAR_LEVELS)],
                    "contact_number": f"0917{index:07d}",
                },
            )
            students.append(user)
        return students

    def _create_document_types(self):
        for item in EXTRA_DOCUMENT_TYPES:
            document_type, created = DocumentType.objects.get_or_create(
                code=item["code"],
                defaults={
                    "name": item["name"],
                    "description": item["description"],
                    "guidelines": item["guidelines"],
                    "is_active": True,
                },
            )
            if not created:
                continue
            for description, mandatory, order in item["requirements"]:
                DocumentRequirement.objects.create(
                    document_type=document_type,
                    description=description,
                    is_mandatory=mandatory,
                    sort_order=order,
                )

    def _reset_requests(self, students):
        requests = DocumentRequest.objects.filter(student__in=students)
        for attachment in RequestAttachment.objects.filter(request__in=requests):
            if attachment.file:
                attachment.file.delete(save=False)
        count = requests.count()
        requests.delete()
        self.stdout.write(f"Removed {count} previously seeded requests.")

    # ------------------------------------------------------------------ requests

    def _build_request(self, student, document_type, target, submitted_at, admins, staff, now):
        S = DocumentRequest.Status
        purpose = self.rng.choice(PURPOSES.get(document_type.code, ["For personal use."]))
        document_request = workflow.submit_request(
            student=student,
            document_type=document_type,
            copies=self.rng.choices([1, 2, 3], weights=[70, 22, 8])[0],
            purpose=purpose,
        )

        mandatory = list(document_type.requirements.filter(is_active=True, is_mandatory=True))
        optional = list(document_type.requirements.filter(is_active=True, is_mandatory=False))
        needs_full = target in {S.FOR_PROCESSING, S.READY_FOR_RELEASE, S.RELEASED}
        if needs_full:
            to_upload = mandatory + [r for r in optional if self.rng.random() < 0.5]
        elif target == S.REJECTED:
            to_upload = mandatory[: max(1, len(mandatory) - self.rng.randint(0, 1))]
        else:
            to_upload = list(mandatory)
            if self.rng.random() < 0.3 and len(to_upload) > 1:
                to_upload = to_upload[:-1]  # still waiting for a file
        for requirement in to_upload:
            title = f"{requirement.description} - {student.student_profile.student_number}"
            workflow.add_attachment(
                document_request=document_request,
                student=student,
                uploaded_file=SimpleUploadedFile(
                    f"{self._slug(requirement.description)}.pdf",
                    minimal_pdf(title),
                    content_type="application/pdf",
                ),
                requirement=requirement,
            )

        admin = self.rng.choice(admins)
        assignee = self.rng.choice(staff)
        # Some open requests have not been routed yet.
        if target != S.SUBMITTED or self.rng.random() < 0.4:
            workflow.assign_staff(
                document_request=document_request, actor=admin, assignee=assignee
            )

        def step(new_status, notes=""):
            workflow.change_status(
                document_request=document_request,
                actor=assignee,
                new_status=new_status,
                notes=notes,
            )

        if target != S.SUBMITTED:
            step(S.UNDER_VERIFICATION, self.rng.choice(VERIFY_NOTES))
        if target == S.REJECTED:
            step(S.REJECTED, self.rng.choice(REJECTION_REASONS))
        if target in {S.FOR_PROCESSING, S.READY_FOR_RELEASE, S.RELEASED}:
            step(S.FOR_PROCESSING, self.rng.choice(PROCESS_NOTES))
        if target in {S.READY_FOR_RELEASE, S.RELEASED}:
            step(S.READY_FOR_RELEASE, self.rng.choice(READY_NOTES))
        if target == S.RELEASED:
            by_rep = self.rng.random() < 0.18
            workflow.record_release(
                document_request=document_request,
                actor=assignee,
                recipient_name=(
                    self.rng.choice(AUTHORIZED_REPS) if by_rep else student.get_full_name()
                ),
                delivery_method=(
                    ReleaseRecord.DeliveryMethod.AUTHORIZED_REPRESENTATIVE
                    if by_rep
                    else ReleaseRecord.DeliveryMethod.PICKUP
                ),
                instructions=self.rng.choice(PICKUP_INSTRUCTIONS),
            )

        self._spread_timestamps(document_request, submitted_at, now)
        return document_request

    def _spread_timestamps(self, document_request, submitted_at, now):
        """Rewrite auto-generated timestamps into a believable timeline."""
        events = list(document_request.events.order_by("id"))
        moment = submitted_at
        stamps = []
        for event in events:
            if event.action == WorkflowEvent.Action.SUBMITTED:
                moment = submitted_at
            elif event.action == WorkflowEvent.Action.ATTACHMENT_ADDED:
                moment += timedelta(minutes=self.rng.randint(1, 12))
            elif event.action == WorkflowEvent.Action.ASSIGNED:
                moment += timedelta(hours=self.rng.uniform(1, 16))
            else:
                moment += timedelta(hours=self.rng.uniform(3, 48))
            stamps.append(min(moment, now - timedelta(minutes=1)))
        # Keep stamps strictly non-decreasing after the clamp to "now".
        for position in range(1, len(stamps)):
            stamps[position] = max(stamps[position], stamps[position - 1])

        for event, stamp in zip(events, stamps):
            WorkflowEvent.objects.filter(pk=event.pk).update(created_at=stamp)

        attachment_stamps = [
            stamp
            for event, stamp in zip(events, stamps)
            if event.action == WorkflowEvent.Action.ATTACHMENT_ADDED
        ]
        for attachment, stamp in zip(
            document_request.attachments.order_by("id"), attachment_stamps
        ):
            RequestAttachment.objects.filter(pk=attachment.pk).update(uploaded_at=stamp)

        # One notification is written per non-attachment event, in the same order.
        notified = [
            (event, stamp)
            for event, stamp in zip(events, stamps)
            if event.action
            in {
                WorkflowEvent.Action.SUBMITTED,
                WorkflowEvent.Action.ASSIGNED,
                WorkflowEvent.Action.STATUS_CHANGED,
            }
        ]
        notifications = list(document_request.notifications.order_by("id"))
        for notification, (_event, stamp) in zip(notifications, notified):
            age = now - stamp
            is_read = age > timedelta(days=3) or self.rng.random() < 0.35
            Notification.objects.filter(pk=notification.pk).update(created_at=stamp, is_read=is_read)

        last = stamps[-1]
        DocumentRequest.objects.filter(pk=document_request.pk).update(
            submitted_at=submitted_at, updated_at=last
        )
        if hasattr(document_request, "release_record"):
            ReleaseRecord.objects.filter(request=document_request).update(released_at=last)

    @staticmethod
    def _slug(text):
        return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")[:50] or "file"

    def _print_summary(self):
        self.stdout.write("")
        self.stdout.write("Database totals:")
        self.stdout.write(f"  Users: {User.objects.count()} "
                          f"(students {User.objects.filter(role=User.Role.STUDENT).count()})")
        self.stdout.write(f"  Document types: {DocumentType.objects.count()}")
        self.stdout.write(f"  Requests: {DocumentRequest.objects.count()}")
        for status, label in DocumentRequest.Status.choices:
            self.stdout.write(
                f"    {label}: {DocumentRequest.objects.filter(status=status).count()}"
            )
        self.stdout.write(f"  Attachments: {RequestAttachment.objects.count()}")
        self.stdout.write(f"  Release records: {ReleaseRecord.objects.count()}")
        self.stdout.write(f"  Workflow events: {WorkflowEvent.objects.count()}")
        self.stdout.write(f"  Notifications: {Notification.objects.count()}")
