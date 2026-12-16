import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from rest_framework.test import APITestCase

from accounts.models import User
from catalog.models import DocumentRequirement, DocumentType
from docrequests.models import DocumentRequest, RequestAttachment, validate_attachment
from docrequests.workflow import (
    _assert_requirements_complete,
    assign_staff,
    change_status,
    record_release,
    submit_request,
)

PASSWORD = "Request-pass-123"


def make_user(username, role):
    return get_user_model().objects.create_user(
        username=username,
        password=PASSWORD,
        role=role,
    )


class RequestWorkflowTests(TestCase):
    def setUp(self):
        self.student = make_user("ana", User.Role.STUDENT)
        self.staff = make_user("records", User.Role.RECORDS_PERSONNEL)
        self.admin = make_user("office", User.Role.ADMINISTRATOR)
        self.document_type = DocumentType.objects.create(
            code="lab",
            name="Laboratory certificate",
            guidelines="Bring a valid school ID when claiming the document.",
        )

    def test_request_numbers_increase_for_the_same_year(self):
        first = submit_request(
            student=self.student,
            document_type=self.document_type,
            copies=1,
            purpose="Scholarship application",
        )
        second = submit_request(
            student=self.student,
            document_type=self.document_type,
            copies=2,
            purpose="Transfer requirements",
        )
        self.assertRegex(first.request_number, r"^DR-\d{4}-00001$")
        self.assertRegex(second.request_number, r"^DR-\d{4}-00002$")
        self.assertEqual(first.events.count(), 1)
        self.assertEqual(first.notifications.count(), 1)

    def test_document_code_is_stored_in_uppercase(self):
        self.assertEqual(self.document_type.code, "LAB")

    def test_student_cannot_change_status(self):
        request = self._submitted_request()
        with self.assertRaises(PermissionDenied):
            change_status(
                document_request=request,
                actor=self.student,
                new_status=DocumentRequest.Status.UNDER_VERIFICATION,
            )

    def test_unassigned_staff_cannot_change_status(self):
        request = self._submitted_request()
        with self.assertRaises(PermissionDenied):
            change_status(
                document_request=request,
                actor=self.staff,
                new_status=DocumentRequest.Status.UNDER_VERIFICATION,
            )

    def test_staff_cannot_skip_to_released(self):
        request = self._submitted_request()
        assign_staff(document_request=request, actor=self.admin, assignee=self.staff)
        with self.assertRaises(ValidationError):
            change_status(
                document_request=request,
                actor=self.staff,
                new_status=DocumentRequest.Status.RELEASED,
            )

    def test_rejection_requires_a_reason_and_stops_the_request(self):
        request = self._submitted_request()
        assign_staff(document_request=request, actor=self.admin, assignee=self.staff)
        change_status(
            document_request=request,
            actor=self.staff,
            new_status=DocumentRequest.Status.UNDER_VERIFICATION,
        )
        with self.assertRaises(ValidationError):
            change_status(
                document_request=request,
                actor=self.staff,
                new_status=DocumentRequest.Status.REJECTED,
                notes="  ",
            )
        change_status(
            document_request=request,
            actor=self.staff,
            new_status=DocumentRequest.Status.REJECTED,
            notes="The enrollment certificate copy is missing.",
        )
        request.refresh_from_db()
        self.assertEqual(request.status, DocumentRequest.Status.REJECTED)
        self.assertIn("missing", request.rejection_reason)
        with self.assertRaises(ValidationError):
            change_status(
                document_request=request,
                actor=self.admin,
                new_status=DocumentRequest.Status.FOR_PROCESSING,
            )

    def test_full_path_through_release(self):
        request = self._submitted_request()
        assign_staff(document_request=request, actor=self.admin, assignee=self.staff)
        for new_status in (
            DocumentRequest.Status.UNDER_VERIFICATION,
            DocumentRequest.Status.FOR_PROCESSING,
            DocumentRequest.Status.READY_FOR_RELEASE,
        ):
            change_status(
                document_request=request,
                actor=self.staff,
                new_status=new_status,
            )
        record_release(
            document_request=request,
            actor=self.staff,
            recipient_name="Ana Cruz",
            delivery_method="pickup",
            instructions="Claim it at the records window.",
        )
        request.refresh_from_db()
        self.assertEqual(request.status, DocumentRequest.Status.RELEASED)
        self.assertEqual(request.release_record.recipient_name, "Ana Cruz")
        self.assertTrue(
            request.student.notifications.filter(kind="release_available").exists()
        )

    def test_inactive_document_type_cannot_be_requested(self):
        self.document_type.is_active = False
        self.document_type.save(update_fields=["is_active"])
        with self.assertRaises(ValidationError):
            submit_request(
                student=self.student,
                document_type=self.document_type,
                copies=1,
                purpose="Enrollment",
            )

    def test_accept_for_processing_requires_mandatory_attachments(self):
        DocumentRequirement.objects.create(
            document_type=self.document_type,
            description="Valid school ID",
            is_mandatory=True,
            sort_order=1,
        )
        DocumentRequirement.objects.create(
            document_type=self.document_type,
            description="Registration form",
            is_mandatory=True,
            sort_order=2,
        )
        request = self._submitted_request()
        assign_staff(document_request=request, actor=self.admin, assignee=self.staff)
        change_status(
            document_request=request,
            actor=self.staff,
            new_status=DocumentRequest.Status.UNDER_VERIFICATION,
        )
        with self.assertRaises(ValidationError):
            change_status(
                document_request=request,
                actor=self.staff,
                new_status=DocumentRequest.Status.FOR_PROCESSING,
            )
        media = tempfile.mkdtemp()
        try:
            with override_settings(MEDIA_ROOT=media):
                for index in range(2):
                    RequestAttachment.objects.create(
                        request=request,
                        file=SimpleUploadedFile(
                            f"proof-{index}.pdf",
                            b"%PDF-1.4",
                            content_type="application/pdf",
                        ),
                        original_name=f"proof-{index}.pdf",
                        uploaded_by=self.student,
                    )
                change_status(
                    document_request=request,
                    actor=self.staff,
                    new_status=DocumentRequest.Status.FOR_PROCESSING,
                )
        finally:
            shutil.rmtree(media, ignore_errors=True)
        request.refresh_from_db()
        self.assertEqual(request.status, DocumentRequest.Status.FOR_PROCESSING)

    def test_linked_uploads_must_cover_each_mandatory_requirement(self):
        school_id = DocumentRequirement.objects.create(
            document_type=self.document_type,
            description="Valid school ID",
            is_mandatory=True,
            sort_order=1,
        )
        registration = DocumentRequirement.objects.create(
            document_type=self.document_type,
            description="Registration form",
            is_mandatory=True,
            sort_order=2,
        )
        request = self._submitted_request()
        media = tempfile.mkdtemp()
        try:
            with override_settings(MEDIA_ROOT=media):
                RequestAttachment.objects.create(
                    request=request,
                    requirement=school_id,
                    file=SimpleUploadedFile("school-id.pdf", b"%PDF-1.4"),
                    original_name="school-id.pdf",
                    uploaded_by=self.student,
                )
                RequestAttachment.objects.create(
                    request=request,
                    file=SimpleUploadedFile("extra.pdf", b"%PDF-1.4"),
                    original_name="extra.pdf",
                    uploaded_by=self.student,
                )
                with self.assertRaisesRegex(ValidationError, "Registration form"):
                    _assert_requirements_complete(request)

                RequestAttachment.objects.create(
                    request=request,
                    requirement=registration,
                    file=SimpleUploadedFile("registration.pdf", b"%PDF-1.4"),
                    original_name="registration.pdf",
                    uploaded_by=self.student,
                )
                _assert_requirements_complete(request)
        finally:
            shutil.rmtree(media, ignore_errors=True)

    def _submitted_request(self):
        return submit_request(
            student=self.student,
            document_type=self.document_type,
            copies=1,
            purpose="Scholarship application",
        )


class AttachmentValidationTests(TestCase):
    def test_rejects_disallowed_extension(self):
        upload = SimpleUploadedFile("notes.exe", b"abc", content_type="application/octet-stream")
        with self.assertRaises(ValidationError):
            validate_attachment(upload)

    @override_settings(MAX_UPLOAD_BYTES=4)
    def test_rejects_oversized_file(self):
        upload = SimpleUploadedFile("note.pdf", b"12345", content_type="application/pdf")
        with self.assertRaises(ValidationError):
            validate_attachment(upload)

    def test_accepts_a_small_pdf(self):
        upload = SimpleUploadedFile("note.pdf", b"%PDF-1.4", content_type="application/pdf")
        validate_attachment(upload)


class RequestApiTests(APITestCase):
    def setUp(self):
        self.media = tempfile.mkdtemp()
        self.settings_override = override_settings(MEDIA_ROOT=self.media)
        self.settings_override.enable()
        self.student = make_user("ana", User.Role.STUDENT)
        self.other_student = make_user("ben", User.Role.STUDENT)
        self.staff = make_user("records", User.Role.RECORDS_PERSONNEL)
        self.admin = make_user("office", User.Role.ADMINISTRATOR)
        self.document_type = DocumentType.objects.get(code="COE")

    def tearDown(self):
        self.settings_override.disable()
        shutil.rmtree(self.media, ignore_errors=True)

    def test_student_can_submit_and_upload_a_supporting_file(self):
        self.client.force_authenticate(self.student)
        created = self.client.post(
            "/api/requests/",
            {
                "document_type": self.document_type.id,
                "copies": 2,
                "purpose": "Scholarship application",
            },
            format="json",
        )
        self.assertEqual(created.status_code, 201, created.data)
        self.assertRegex(created.data["request_number"], r"^DR-\d{4}-\d{5}$")
        self.assertEqual(created.data["status"], "submitted")
        self.assertEqual(created.data["events"][0]["action"], "submitted")

        upload = SimpleUploadedFile("school-id.pdf", b"%PDF-1.4", content_type="application/pdf")
        attached = self.client.post(
            f"/api/requests/{created.data['id']}/attachments/",
            {"file": upload},
            format="multipart",
        )
        self.assertEqual(attached.status_code, 201, attached.data)
        self.assertEqual(attached.data["original_name"], "school-id.pdf")

        detail = self.client.get(f"/api/requests/{created.data['id']}/")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(len(detail.data["attachments"]), 1)

    def test_requirement_upload_is_linked_and_retry_replaces_that_requirement(self):
        requirement = DocumentRequirement.objects.create(
            document_type=self.document_type,
            description="Valid school ID",
            is_mandatory=True,
        )
        request_id = self._submit(self.student)
        self.client.force_authenticate(self.student)

        first = self.client.post(
            f"/api/requests/{request_id}/attachments/",
            {
                "file": SimpleUploadedFile("school-id.pdf", b"%PDF-1.4"),
                "requirement": str(requirement.id),
            },
            format="multipart",
        )
        self.assertEqual(first.status_code, 201, first.data)
        self.assertEqual(first.data["requirement_id"], requirement.id)

        retry = self.client.post(
            f"/api/requests/{request_id}/attachments/",
            {
                "file": SimpleUploadedFile("school-id-retry.pdf", b"%PDF-1.5"),
                "requirement": str(requirement.id),
            },
            format="multipart",
        )
        self.assertEqual(retry.status_code, 201, retry.data)
        self.assertEqual(retry.data["id"], first.data["id"])
        self.assertEqual(RequestAttachment.objects.filter(request_id=request_id).count(), 1)
        self.assertEqual(retry.data["requirement_id"], requirement.id)

    def test_rejected_file_is_not_stored(self):
        self.client.force_authenticate(self.student)
        created = self.client.post(
            "/api/requests/",
            {
                "document_type": self.document_type.id,
                "copies": 1,
                "purpose": "Transfer",
            },
            format="json",
        )
        upload = SimpleUploadedFile("notes.exe", b"abc", content_type="application/octet-stream")
        response = self.client.post(
            f"/api/requests/{created.data['id']}/attachments/",
            {"file": upload},
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)
        saved = DocumentRequest.objects.get(pk=created.data["id"])
        self.assertEqual(saved.attachments.count(), 0)

    def test_another_student_cannot_see_the_request(self):
        request_id = self._submit(self.student)
        self.client.force_authenticate(self.other_student)
        response = self.client.get(f"/api/requests/{request_id}/")
        self.assertEqual(response.status_code, 404)
        listing = self.client.get("/api/requests/")
        self.assertEqual(listing.data["count"], 0)

    def test_records_staff_see_only_assigned_requests(self):
        request_id = self._submit(self.student)
        self.client.force_authenticate(self.staff)
        hidden = self.client.get("/api/requests/")
        self.assertEqual(hidden.data["count"], 0)
        self.client.force_authenticate(self.admin)
        visible = self.client.get("/api/requests/")
        self.assertEqual(visible.data["count"], 1)
        self.assertEqual(visible.data["results"][0]["id"], request_id)

    def test_staff_cannot_submit_a_student_request(self):
        self.client.force_authenticate(self.staff)
        response = self.client.post(
            "/api/requests/",
            {
                "document_type": self.document_type.id,
                "copies": 1,
                "purpose": "Not a student",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_zero_copies_is_rejected(self):
        self.client.force_authenticate(self.student)
        response = self.client.post(
            "/api/requests/",
            {
                "document_type": self.document_type.id,
                "copies": 0,
                "purpose": "Scholarship",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def _submit(self, user):
        self.client.force_authenticate(user)
        response = self.client.post(
            "/api/requests/",
            {
                "document_type": self.document_type.id,
                "copies": 1,
                "purpose": "Scholarship application",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        return response.data["id"]

    def test_assigned_staff_can_release_and_student_is_notified(self):
        request_id = self._submit(self.student)
        self.client.force_authenticate(self.admin)
        staff_list = self.client.get("/api/auth/staff/")
        self.assertEqual(staff_list.status_code, 200)
        self.assertTrue(any(person["username"] == "records" for person in staff_list.data))

        assigned = self.client.post(
            f"/api/requests/{request_id}/assign/",
            {"assignee": self.staff.id},
            format="json",
        )
        self.assertEqual(assigned.status_code, 200, assigned.data)
        self.assertEqual(assigned.data["assigned_to_username"], "records")

        self.client.force_authenticate(self.student)
        for index in range(2):
            upload = SimpleUploadedFile(
                f"school-id-{index}.pdf",
                b"%PDF-1.4",
                content_type="application/pdf",
            )
            attached = self.client.post(
                f"/api/requests/{request_id}/attachments/",
                {"file": upload},
                format="multipart",
            )
            self.assertEqual(attached.status_code, 201, attached.data)

        self.client.force_authenticate(self.staff)
        skipped = self.client.post(
            f"/api/requests/{request_id}/status/",
            {"status": "released", "notes": ""},
            format="json",
        )
        self.assertEqual(skipped.status_code, 400)

        for new_status in ("under_verification", "for_processing", "ready_for_release"):
            moved = self.client.post(
                f"/api/requests/{request_id}/status/",
                {"status": new_status, "notes": "Checked."},
                format="json",
            )
            self.assertEqual(moved.status_code, 200, moved.data)
            self.assertEqual(moved.data["status"], new_status)

        released = self.client.post(
            f"/api/requests/{request_id}/release/",
            {
                "recipient_name": "Ana Cruz",
                "delivery_method": "pickup",
                "instructions": "Claim it at the records window.",
            },
            format="json",
        )
        self.assertEqual(released.status_code, 200, released.data)
        self.assertEqual(released.data["status"], "released")
        self.assertEqual(released.data["release"]["recipient_name"], "Ana Cruz")
        self.assertEqual(released.data["release"]["delivery_method"], "pickup")

        self.client.force_authenticate(self.student)
        notes = self.client.get("/api/notifications/")
        self.assertEqual(notes.status_code, 200)
        kinds = [item["kind"] for item in notes.data["results"]]
        self.assertIn("release_available", kinds)
        release_note = next(item for item in notes.data["results"] if item["kind"] == "release_available")
        marked = self.client.post(f"/api/notifications/{release_note['id']}/read/")
        self.assertEqual(marked.status_code, 200)
        self.assertTrue(marked.data["is_read"])

    def test_rejection_requires_a_reason_and_blocks_later_changes(self):
        request_id = self._submit(self.student)
        self.client.force_authenticate(self.admin)
        self.client.post(
            f"/api/requests/{request_id}/assign/",
            {"assignee": self.staff.id},
            format="json",
        )
        self.client.force_authenticate(self.staff)
        self.client.post(
            f"/api/requests/{request_id}/status/",
            {"status": "under_verification", "notes": ""},
            format="json",
        )
        missing_reason = self.client.post(
            f"/api/requests/{request_id}/status/",
            {"status": "rejected", "notes": " "},
            format="json",
        )
        self.assertEqual(missing_reason.status_code, 400)
        rejected = self.client.post(
            f"/api/requests/{request_id}/status/",
            {"status": "rejected", "notes": "The registration form is missing."},
            format="json",
        )
        self.assertEqual(rejected.status_code, 200, rejected.data)
        self.assertEqual(rejected.data["rejection_reason"], "The registration form is missing.")
        later = self.client.post(
            f"/api/requests/{request_id}/status/",
            {"status": "for_processing", "notes": ""},
            format="json",
        )
        self.assertEqual(later.status_code, 400)

    def test_student_cannot_change_status(self):
        request_id = self._submit(self.student)
        self.client.force_authenticate(self.student)
        response = self.client.post(
            f"/api/requests/{request_id}/status/",
            {"status": "under_verification", "notes": ""},
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_staff_can_read_request_reports(self):
        self._submit(self.student)
        self.client.force_authenticate(self.student)
        denied = self.client.get("/api/reports/requests/")
        self.assertEqual(denied.status_code, 403)
        self.client.force_authenticate(self.admin)
        response = self.client.get("/api/reports/requests/")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["volume"], 1)
        self.assertEqual(response.data["scope"], "all")
        self.assertIn("turnaround", response.data)
        self.assertIn("chart", response.data)

    def test_student_can_replace_and_remove_own_attachment(self):
        self.client.force_authenticate(self.student)
        created = self.client.post(
            "/api/requests/",
            {
                "document_type": self.document_type.id,
                "copies": 1,
                "purpose": "Correcting a file",
            },
            format="json",
        )
        request_id = created.data["id"]
        first = SimpleUploadedFile("first.pdf", b"%PDF-1.4", content_type="application/pdf")
        attached = self.client.post(
            f"/api/requests/{request_id}/attachments/",
            {"file": first},
            format="multipart",
        )
        self.assertEqual(attached.status_code, 201, attached.data)
        attachment_id = attached.data["id"]

        replacement = SimpleUploadedFile("second.pdf", b"%PDF-1.5", content_type="application/pdf")
        replaced = self.client.post(
            f"/api/requests/{request_id}/attachments/{attachment_id}/replace/",
            {"file": replacement},
            format="multipart",
        )
        self.assertEqual(replaced.status_code, 200, replaced.data)
        self.assertEqual(replaced.data["original_name"], "second.pdf")
        self.assertEqual(RequestAttachment.objects.filter(request_id=request_id).count(), 1)

        removed = self.client.post(
            f"/api/requests/{request_id}/attachments/{attachment_id}/remove/",
            {},
            format="json",
        )
        self.assertEqual(removed.status_code, 204)
        self.assertEqual(RequestAttachment.objects.filter(request_id=request_id).count(), 0)
        detail = self.client.get(f"/api/requests/{request_id}/")
        actions = [event["action"] for event in detail.data["events"]]
        self.assertIn("attachment_added", actions)
        self.assertIn("attachment_replaced", actions)
        self.assertIn("attachment_removed", actions)

    def test_student_cannot_edit_attachments_after_processing(self):
        DocumentRequirement.objects.filter(document_type=self.document_type).delete()
        request_id = self._submit(self.student)
        self.client.force_authenticate(self.student)
        upload = SimpleUploadedFile("school-id.pdf", b"%PDF-1.4", content_type="application/pdf")
        attached = self.client.post(
            f"/api/requests/{request_id}/attachments/",
            {"file": upload},
            format="multipart",
        )
        self.assertEqual(attached.status_code, 201, attached.data)
        attachment_id = attached.data["id"]

        self.client.force_authenticate(self.admin)
        assigned = self.client.post(
            f"/api/requests/{request_id}/assign/",
            {"assignee": self.staff.id},
            format="json",
        )
        self.assertEqual(assigned.status_code, 200, assigned.data)
        self.client.force_authenticate(self.staff)
        verifying = self.client.post(
            f"/api/requests/{request_id}/status/",
            {"status": "under_verification", "notes": ""},
            format="json",
        )
        self.assertEqual(verifying.status_code, 200, verifying.data)
        processing = self.client.post(
            f"/api/requests/{request_id}/status/",
            {"status": "for_processing", "notes": ""},
            format="json",
        )
        self.assertEqual(processing.status_code, 200, processing.data)
        self.assertEqual(processing.data["status"], "for_processing")

        self.client.force_authenticate(self.student)
        blocked = self.client.post(
            f"/api/requests/{request_id}/attachments/{attachment_id}/remove/",
            {},
            format="json",
        )
        self.assertEqual(blocked.status_code, 400)
