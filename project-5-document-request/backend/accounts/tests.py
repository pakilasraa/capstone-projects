from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APITestCase

from accounts.models import StudentProfile, User

PASSWORD = "Request-pass-123"

# Minimal valid 1x1 PNG.
_PNG_BYTES = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\x0f\x00"
    b"\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82"
)


class AuthenticationApiTests(APITestCase):
    def test_student_can_register_and_read_profile(self):
        response = self.client.post(
            "/api/auth/register/",
            {
                "username": "ana",
                "password": PASSWORD,
                "password_confirm": PASSWORD,
                "first_name": "Ana",
                "last_name": "Cruz",
                "email": "ana@example.com",
                "student_number": "2026-0001",
                "program": "BS Information Technology",
                "year_level": "3rd Year",
                "contact_number": "09171234567",
                "role": "administrator",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["user"]["role"], User.Role.STUDENT)
        self.assertEqual(
            response.data["user"]["student_profile"]["student_number"],
            "2026-0001",
        )
        self.assertTrue(StudentProfile.objects.filter(student_number="2026-0001").exists())

        self.client.credentials(HTTP_AUTHORIZATION=f"Token {response.data['token']}")
        me = self.client.get("/api/auth/me/")
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.data["username"], "ana")

    def test_duplicate_student_number_is_rejected(self):
        self._register("ana", "2026-0001")
        response = self._register("ben", "2026-0001")
        self.assertEqual(response.status_code, 400)

    def test_login_logout_and_protected_profile(self):
        self._register("ana", "2026-0001")
        anonymous = self.client.get("/api/auth/me/")
        self.assertEqual(anonymous.status_code, 401)

        bad_login = self.client.post(
            "/api/auth/login/",
            {"username": "ana", "password": "wrong-password"},
            format="json",
        )
        self.assertEqual(bad_login.status_code, 400)

        login = self.client.post(
            "/api/auth/login/",
            {"username": "ana", "password": PASSWORD},
            format="json",
        )
        self.assertEqual(login.status_code, 200)
        token = login.data["token"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        logout = self.client.post("/api/auth/logout/")
        self.assertEqual(logout.status_code, 204)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        me = self.client.get("/api/auth/me/")
        self.assertEqual(me.status_code, 401)

    def test_only_an_administrator_can_list_staff(self):
        from django.contrib.auth import get_user_model

        user_model = get_user_model()
        student = user_model.objects.create_user(
            username="ana2",
            password=PASSWORD,
            role=User.Role.STUDENT,
        )
        admin = user_model.objects.create_user(
            username="office2",
            password=PASSWORD,
            role=User.Role.ADMINISTRATOR,
        )
        self.client.force_authenticate(student)
        denied = self.client.get("/api/auth/staff/")
        self.assertEqual(denied.status_code, 403)
        self.client.force_authenticate(admin)
        allowed = self.client.get("/api/auth/staff/")
        self.assertEqual(allowed.status_code, 200)
        self.assertTrue(any(person["username"] == "office2" for person in allowed.data))

    def test_student_can_upload_and_remove_profile_photo(self):
        registered = self._register("ana", "2026-0001")
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {registered.data['token']}")
        upload = self.client.post(
            "/api/auth/me/",
            {"photo": SimpleUploadedFile("avatar.png", _PNG_BYTES, content_type="image/png")},
            format="multipart",
        )
        self.assertEqual(upload.status_code, 200, upload.data)
        self.assertTrue(upload.data["photo_url"])
        user = User.objects.get(username="ana")
        self.assertTrue(bool(user.avatar))

        removed = self.client.delete("/api/auth/me/")
        self.assertEqual(removed.status_code, 200, removed.data)
        self.assertIsNone(removed.data["photo_url"])
        user.refresh_from_db()
        self.assertFalse(bool(user.avatar))

    def _register(self, username, student_number):
        return self.client.post(
            "/api/auth/register/",
            {
                "username": username,
                "password": PASSWORD,
                "password_confirm": PASSWORD,
                "first_name": "Ana",
                "last_name": "Cruz",
                "student_number": student_number,
                "program": "BS Information Technology",
                "year_level": "3rd Year",
                "contact_number": "09171234567",
            },
            format="json",
        )
