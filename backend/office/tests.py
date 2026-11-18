from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from catalog.models import DocumentType
from docrequests.models import DocumentRequest
from docrequests.workflow import submit_request

PASSWORD = "Request-pass-123"


def make_user(username, role):
    return get_user_model().objects.create_user(
        username=username,
        password=PASSWORD,
        role=role,
    )


class OfficeWebsiteTests(TestCase):
    def setUp(self):
        self.student = make_user("ana", User.Role.STUDENT)
        self.staff = make_user("records", User.Role.RECORDS_PERSONNEL)
        self.admin = make_user("office", User.Role.ADMINISTRATOR)
        self.document_type = DocumentType.objects.get(code="COE")
        self.document_request = submit_request(
            student=self.student,
            document_type=self.document_type,
            copies=1,
            purpose="Scholarship application",
        )

    def test_anonymous_user_is_sent_to_the_office_login(self):
        response = self.client.get(reverse("office:dashboard"))
        self.assertRedirects(response, "/login/?next=/")

    def test_student_cannot_sign_in_to_the_office(self):
        response = self.client.post(
            reverse("office:login"),
            {"username": "ana", "password": PASSWORD},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "mobile app")

    def test_staff_sees_only_assigned_requests(self):
        self.client.force_login(self.staff)
        response = self.client.get(reverse("office:requests"))
        self.assertNotContains(response, self.document_request.request_number)
        self.client.force_login(self.admin)
        response = self.client.get(reverse("office:requests"))
        self.assertContains(response, self.document_request.request_number)

    def test_admin_can_assign_and_staff_can_start_verification(self):
        self.client.force_login(self.admin)
        dashboard = self.client.get(reverse("office:dashboard"))
        self.assertContains(dashboard, "Pending")
        self.assertContains(dashboard, "Average turnaround")
        detail = reverse("office:request_detail", args=[self.document_request.pk])
        assigned = self.client.post(
            detail,
            {"action": "assign", "assignee": self.staff.pk},
        )
        self.assertRedirects(assigned, detail)
        self.client.force_login(self.staff)
        moved = self.client.post(
            detail,
            {"action": "status", "status": DocumentRequest.Status.UNDER_VERIFICATION},
        )
        self.assertRedirects(moved, detail)
        self.document_request.refresh_from_db()
        self.assertEqual(self.document_request.status, DocumentRequest.Status.UNDER_VERIFICATION)
        self.assertEqual(self.document_request.assigned_to, self.staff)

    def test_records_staff_cannot_open_the_people_page(self):
        self.client.force_login(self.staff)
        response = self.client.get(reverse("office:people"))
        self.assertRedirects(response, reverse("office:dashboard"))

    def test_administrator_can_edit_a_staff_account(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("office:people"),
            {
                "action": "update",
                "user_id": self.staff.pk,
                "first_name": "Records",
                "last_name": "Staff",
                "role": User.Role.RECORDS_PERSONNEL,
                "is_active": "on",
            },
        )
        self.assertRedirects(response, reverse("office:people"))
        self.staff.refresh_from_db()
        self.assertEqual(self.staff.first_name, "Records")
        self.assertEqual(self.staff.last_name, "Staff")

    def test_administrator_can_delete_an_unused_account(self):
        extra = make_user("temp.staff", User.Role.RECORDS_PERSONNEL)
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("office:people"),
            {"action": "delete", "user_id": extra.pk},
        )
        self.assertRedirects(response, reverse("office:people"))
        self.assertFalse(User.objects.filter(pk=extra.pk).exists())

    def test_administrator_cannot_delete_their_own_account(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("office:people"),
            {"action": "delete", "user_id": self.admin.pk},
        )
        self.assertRedirects(response, reverse("office:people"))
        self.assertTrue(User.objects.filter(pk=self.admin.pk).exists())

    def test_account_on_a_request_is_kept(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("office:people"),
            {"action": "delete", "user_id": self.student.pk},
            follow=True,
        )
        self.assertContains(response, "cannot be deleted")
        self.assertTrue(User.objects.filter(pk=self.student.pk).exists())
