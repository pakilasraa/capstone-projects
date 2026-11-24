from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import AttendanceRecord, Organization, Placement

User = get_user_model()


class OJTApiTests(APITestCase):
    def setUp(self):
        self.coordinator = User.objects.create_user(
            username="coord",
            password="pass12345",
            role=User.Role.COORDINATOR,
            first_name="Coord",
        )
        self.supervisor = User.objects.create_user(
            username="super",
            password="pass12345",
            role=User.Role.SUPERVISOR,
            first_name="Super",
        )
        self.intern = User.objects.create_user(
            username="student",
            password="pass12345",
            role=User.Role.INTERN,
            first_name="Student",
            student_id="S-1",
        )
        self.org = Organization.objects.create(name="Partner Co")
        self.placement = Placement.objects.create(
            intern=self.intern,
            organization=self.org,
            supervisor=self.supervisor,
            required_hours=Decimal("100.00"),
            start_date=timezone.localdate() - timedelta(days=7),
            status=Placement.Status.ACTIVE,
        )

    def auth(self, user):
        response = self.client.post(
            reverse("api-login"),
            {"username": user.username, "password": "pass12345"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")

    def test_login_returns_user_payload(self):
        response = self.client.post(
            reverse("api-login"),
            {"username": "student", "password": "pass12345"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["user"]["role"], "intern")

    def test_intern_time_in_and_supervisor_approve(self):
        self.auth(self.intern)
        response = self.client.post(
            "/api/attendance/time-in/",
            {"latitude": "14.600000", "longitude": "121.000000", "location_label": "Office"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        attendance_id = response.data["id"]

        record = AttendanceRecord.objects.get(pk=attendance_id)
        record.time_in = timezone.now() - timedelta(hours=8)
        record.save(update_fields=["time_in", "hours"])

        response = self.client.post(f"/api/attendance/{attendance_id}/time-out/", {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreater(Decimal(str(response.data["hours"])), Decimal("0"))

        self.auth(self.supervisor)
        response = self.client.post(
            f"/api/attendance/{attendance_id}/review/",
            {"status": "approved", "review_notes": "Verified on site"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], AttendanceRecord.Status.APPROVED)

        self.placement.refresh_from_db()
        self.assertGreater(self.placement.validated_hours, Decimal("0"))

    def test_intern_cannot_create_placement(self):
        self.auth(self.intern)
        response = self.client.post(
            "/api/placements/",
            {
                "intern": self.intern.id,
                "organization": self.org.id,
                "supervisor": self.supervisor.id,
                "required_hours": "100.00",
                "start_date": str(timezone.localdate()),
                "status": "active",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_progress_report_scoped_to_intern(self):
        self.auth(self.intern)
        response = self.client.get("/api/reports/progress/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["placement_id"], self.placement.id)

    def test_accomplishment_submit_and_supervisor_review(self):
        self.auth(self.intern)
        created = self.client.post(
            "/api/accomplishments/",
            {
                "placement": self.placement.id,
                "title": "Configured staging database",
                "narrative": "Prepared the internship monitoring schema and seed data.",
                "date": str(timezone.localdate()),
            },
            format="json",
        )
        self.assertEqual(created.status_code, status.HTTP_201_CREATED, created.data)
        item_id = created.data["id"]

        self.auth(self.supervisor)
        reviewed = self.client.post(
            f"/api/accomplishments/{item_id}/review/",
            {"status": "approved", "review_notes": "Clear write-up"},
            format="json",
        )
        self.assertEqual(reviewed.status_code, status.HTTP_200_OK, reviewed.data)
        self.assertEqual(reviewed.data["status"], "approved")

    def test_supervisor_can_submit_evaluation(self):
        self.auth(self.supervisor)
        response = self.client.post(
            "/api/evaluations/",
            {
                "placement": self.placement.id,
                "technical_skills": 4,
                "communication": 5,
                "professionalism": 4,
                "teamwork": 4,
                "adaptability": 5,
                "comments": "Reliable and proactive.",
                "recommendation": "Ready for completion clearance.",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(str(response.data["overall_rating"]), "4.40")

    def test_duplicate_time_in_is_rejected(self):
        self.auth(self.intern)
        first = self.client.post(
            "/api/attendance/time-in/",
            {"latitude": "14.600000", "longitude": "121.000000"},
            format="json",
        )
        self.assertEqual(first.status_code, status.HTTP_201_CREATED, first.data)
        second = self.client.post(
            "/api/attendance/time-in/",
            {"latitude": "14.600000", "longitude": "121.000000"},
            format="json",
        )
        self.assertEqual(second.status_code, status.HTTP_400_BAD_REQUEST)

    def test_rejected_attendance_excluded_from_validated_hours(self):
        self.auth(self.intern)
        created = self.client.post(
            "/api/attendance/time-in/",
            {"latitude": "14.600000", "longitude": "121.000000"},
            format="json",
        )
        attendance_id = created.data["id"]
        record = AttendanceRecord.objects.get(pk=attendance_id)
        record.time_in = timezone.now() - timedelta(hours=8)
        record.save(update_fields=["time_in", "hours"])
        self.client.post(f"/api/attendance/{attendance_id}/time-out/", {}, format="json")

        self.auth(self.supervisor)
        self.client.post(
            f"/api/attendance/{attendance_id}/review/",
            {"status": "rejected", "review_notes": "Wrong site"},
            format="json",
        )
        self.placement.refresh_from_db()
        self.assertEqual(self.placement.validated_hours, Decimal("0.00"))

    def test_evaluation_score_bounds(self):
        self.auth(self.supervisor)
        response = self.client.post(
            "/api/evaluations/",
            {
                "placement": self.placement.id,
                "technical_skills": 6,
                "communication": 5,
                "professionalism": 4,
                "teamwork": 4,
                "adaptability": 5,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_missing_submissions_and_attendance_reports(self):
        self.auth(self.coordinator)
        missing = self.client.get("/api/reports/missing-submissions/")
        self.assertEqual(missing.status_code, status.HTTP_200_OK)
        self.assertIsInstance(missing.data, list)
        self.assertGreater(len(missing.data), 0)
        attendance = self.client.get("/api/reports/attendance/")
        self.assertEqual(attendance.status_code, status.HTTP_200_OK)
        self.assertEqual(attendance.data[0]["placement_id"], self.placement.id)
        evaluations = self.client.get("/api/reports/evaluations/")
        self.assertEqual(evaluations.status_code, status.HTTP_200_OK)
        self.assertFalse(evaluations.data[0]["has_evaluation"])

    def test_attachment_rejects_disallowed_extension(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        self.auth(self.intern)
        bad_file = SimpleUploadedFile("notes.exe", b"MZ", content_type="application/octet-stream")
        response = self.client.post(
            "/api/accomplishments/",
            {
                "placement": self.placement.id,
                "title": "Bad attachment",
                "narrative": "Should fail validation.",
                "date": str(timezone.localdate()),
                "attachment": bad_file,
            },
            format="multipart",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
