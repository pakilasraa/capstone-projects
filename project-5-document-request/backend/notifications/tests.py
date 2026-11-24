from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from accounts.models import User
from catalog.models import DocumentType
from docrequests.models import DocumentRequest
from docrequests.workflow import assign_staff, change_status, submit_request
from notifications.models import Notification

PASSWORD = "Notify-pass-123"


def make_user(username, role):
    return get_user_model().objects.create_user(
        username=username,
        password=PASSWORD,
        role=role,
    )


class NotificationApiTests(APITestCase):
    def setUp(self):
        self.student = make_user("ana", User.Role.STUDENT)
        self.staff = make_user("records", User.Role.RECORDS_PERSONNEL)
        self.other_staff = make_user("clerk", User.Role.RECORDS_PERSONNEL)
        self.admin = make_user("office", User.Role.ADMINISTRATOR)
        self.document_type = DocumentType.objects.create(
            code="ntf",
            name="Notification test certificate",
            guidelines="Bring a valid school ID.",
        )
        self.request = submit_request(
            student=self.student,
            document_type=self.document_type,
            copies=1,
            purpose="Scholarship application",
        )

    def test_list_returns_only_the_signed_in_user_notifications(self):
        assign_staff(document_request=self.request, actor=self.admin, assignee=self.staff)
        self.client.force_authenticate(self.staff)
        mine = self.client.get("/api/notifications/")
        self.assertEqual(mine.status_code, 200)
        self.assertEqual(mine.data["count"], 1)
        self.assertEqual(mine.data["results"][0]["kind"], Notification.Kind.ASSIGNMENT)
        self.assertEqual(mine.data["results"][0]["request"], self.request.id)

        self.client.force_authenticate(self.other_staff)
        other = self.client.get("/api/notifications/")
        self.assertEqual(other.status_code, 200)
        self.assertEqual(other.data["count"], 0)

    def test_assignment_creates_unread_notification_for_assignee(self):
        assign_staff(document_request=self.request, actor=self.admin, assignee=self.staff)
        note = Notification.objects.get(recipient=self.staff, kind=Notification.Kind.ASSIGNMENT)
        self.assertFalse(note.is_read)
        self.assertIn(self.request.request_number, note.title)
        self.assertEqual(note.request_id, self.request.id)

    def test_status_change_notifies_the_student(self):
        assign_staff(document_request=self.request, actor=self.admin, assignee=self.staff)
        change_status(
            document_request=self.request,
            actor=self.staff,
            new_status=DocumentRequest.Status.UNDER_VERIFICATION,
            notes="Checking attachments.",
        )
        note = Notification.objects.filter(
            recipient=self.student,
            kind=Notification.Kind.STATUS_CHANGE,
        ).latest("created_at")
        self.assertIn("under verification", note.title.lower())
        self.assertFalse(note.is_read)

        self.client.force_authenticate(self.student)
        listed = self.client.get("/api/notifications/")
        self.assertEqual(listed.status_code, 200)
        kinds = [item["kind"] for item in listed.data["results"]]
        self.assertIn(Notification.Kind.STATUS_CHANGE, kinds)

    def test_mark_read_updates_only_own_notification(self):
        assign_staff(document_request=self.request, actor=self.admin, assignee=self.staff)
        note = Notification.objects.get(recipient=self.staff, kind=Notification.Kind.ASSIGNMENT)

        self.client.force_authenticate(self.other_staff)
        denied = self.client.post(f"/api/notifications/{note.id}/read/")
        self.assertEqual(denied.status_code, 404)

        self.client.force_authenticate(self.staff)
        marked = self.client.post(f"/api/notifications/{note.id}/read/")
        self.assertEqual(marked.status_code, 200)
        self.assertTrue(marked.data["is_read"])
        note.refresh_from_db()
        self.assertTrue(note.is_read)

    def test_unread_filter(self):
        assign_staff(document_request=self.request, actor=self.admin, assignee=self.staff)
        note = Notification.objects.get(recipient=self.staff)
        note.is_read = True
        note.save(update_fields=["is_read"])

        self.client.force_authenticate(self.staff)
        unread = self.client.get("/api/notifications/", {"is_read": "false"})
        self.assertEqual(unread.status_code, 200)
        self.assertEqual(unread.data["count"], 0)
        all_notes = self.client.get("/api/notifications/")
        self.assertEqual(all_notes.data["count"], 1)

    def test_mark_all_read(self):
        assign_staff(document_request=self.request, actor=self.admin, assignee=self.staff)
        self.client.force_authenticate(self.staff)
        response = self.client.post("/api/notifications/read-all/")
        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(response.data["updated"], 1)
        unread = self.client.get("/api/notifications/", {"is_read": "false"})
        self.assertEqual(unread.data["count"], 0)
