from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from catalog.models import DocumentRequirement, DocumentType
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

    def test_administrator_can_search_and_filter_people(self):
        self.client.force_login(self.admin)
        page = self.client.get(reverse("office:people"), {"q": "records", "role": "records_personnel"})
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "records")
        usernames = [user.username for user in page.context["users"]]
        self.assertIn(self.staff.username, usernames)
        self.assertNotIn(self.student.username, usernames)
        self.assertContains(page, "Total people")

    def test_administrator_can_create_staff_and_student_from_modal(self):
        self.client.force_login(self.admin)
        staff_created = self.client.post(
            reverse("office:people"),
            {
                "action": "create",
                "first_name": "New",
                "last_name": "Clerk",
                "username": "new.clerk",
                "email": "clerk@example.com",
                "password": PASSWORD,
                "password_confirm": PASSWORD,
                "role": User.Role.RECORDS_PERSONNEL,
                "is_active": "on",
            },
        )
        self.assertRedirects(staff_created, reverse("office:people"))
        self.assertTrue(User.objects.filter(username="new.clerk", role=User.Role.RECORDS_PERSONNEL).exists())

        student_created = self.client.post(
            reverse("office:people"),
            {
                "action": "create",
                "first_name": "Pat",
                "last_name": "Lee",
                "username": "pat.lee",
                "password": PASSWORD,
                "password_confirm": PASSWORD,
                "role": User.Role.STUDENT,
                "is_active": "on",
                "student_number": "2026-99999",
                "program": "BSIT",
                "year_level": "3",
                "contact_number": "09171234567",
            },
        )
        self.assertRedirects(student_created, reverse("office:people"))
        created = User.objects.get(username="pat.lee")
        self.assertTrue(created.is_student)
        self.assertEqual(created.student_profile.student_number, "2026-99999")

    def test_rejected_student_password_is_shown_on_the_password_field(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("office:people"),
            {
                "action": "create",
                "first_name": "Pat",
                "last_name": "Lee",
                "username": "pat.lee",
                "password": "20269999",
                "password_confirm": "20269999",
                "role": User.Role.STUDENT,
                "is_active": "on",
                "student_number": "2026-99999",
                "program": "BSIT",
                "year_level": "3",
                "contact_number": "09171234567",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="pat.lee").exists())
        self.assertIn("password", response.context["create_form"].errors)
        self.assertContains(response, "This password is entirely numeric.")

    def test_administrator_cannot_deactivate_last_admin(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("office:people"),
            {"action": "deactivate", "user_id": self.admin.pk},
            follow=True,
        )
        self.assertContains(response, "cannot deactivate your own account")
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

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

    def test_administrator_can_manage_catalog_from_modals(self):
        self.client.force_login(self.admin)
        page = self.client.get(reverse("office:catalog"))
        self.assertContains(page, "Add document type")
        self.assertContains(page, "Requirements")

        created = self.client.post(
            reverse("office:catalog"),
            {
                "action": "create_type",
                "code": "clr",
                "name": "Clearance certificate",
                "description": "Campus clearance",
                "guidelines": "Bring a valid school ID.",
                "is_active": "on",
            },
        )
        self.assertRedirects(created, reverse("office:catalog"))
        document_type = DocumentType.objects.get(code="CLR")
        self.assertEqual(document_type.name, "Clearance certificate")

        updated = self.client.post(
            reverse("office:catalog"),
            {
                "action": "update_type",
                "document_type_id": document_type.pk,
                "code": "clr",
                "name": "Clearance certificate",
                "description": "Updated description",
                "guidelines": "Bring a valid school ID.",
                "is_active": "on",
            },
        )
        self.assertRedirects(updated, reverse("office:catalog"))
        document_type.refresh_from_db()
        self.assertEqual(document_type.description, "Updated description")

        added = self.client.post(
            reverse("office:catalog"),
            {
                "action": "create_requirement",
                "document_type_id": document_type.pk,
                "description": "School ID",
                "is_mandatory": "on",
                "is_active": "on",
            },
        )
        self.assertRedirects(
            added,
            f"{reverse('office:catalog')}?manage={document_type.pk}&modal=manage",
        )
        requirement = DocumentRequirement.objects.get(
            document_type=document_type,
            description="School ID",
        )
        self.assertTrue(requirement.is_mandatory)
        self.assertTrue(requirement.is_active)

        second = self.client.post(
            reverse("office:catalog"),
            {
                "action": "create_requirement",
                "document_type_id": document_type.pk,
                "description": "Authorization letter",
                "is_active": "on",
            },
        )
        self.assertEqual(second.status_code, 302)
        other = DocumentRequirement.objects.get(
            document_type=document_type,
            description="Authorization letter",
        )
        self.assertFalse(other.is_mandatory)

        moved = self.client.post(
            reverse("office:catalog"),
            {
                "action": "move_requirement",
                "requirement_id": other.pk,
                "direction": "up",
            },
        )
        self.assertEqual(moved.status_code, 302)
        requirement.refresh_from_db()
        other.refresh_from_db()
        self.assertLess(other.sort_order, requirement.sort_order)

        deactivated = self.client.post(
            reverse("office:catalog"),
            {
                "action": "deactivate_requirement",
                "requirement_id": other.pk,
            },
        )
        self.assertEqual(deactivated.status_code, 302)
        other.refresh_from_db()
        self.assertFalse(other.is_active)

    def test_records_staff_cannot_change_the_catalog(self):
        self.client.force_login(self.staff)
        response = self.client.post(
            reverse("office:catalog"),
            {
                "action": "create_type",
                "code": "xyz",
                "name": "Should fail",
                "guidelines": "No",
            },
            follow=True,
        )
        self.assertContains(response, "Only an administrator")
        self.assertFalse(DocumentType.objects.filter(code="XYZ").exists())
