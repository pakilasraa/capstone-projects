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
