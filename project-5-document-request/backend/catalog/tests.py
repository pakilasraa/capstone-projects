from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from accounts.models import User
from catalog.models import DocumentRequirement, DocumentType

PASSWORD = "Request-pass-123"


class CatalogApiTests(APITestCase):
    def setUp(self):
        user_model = get_user_model()
        self.student = user_model.objects.create_user(
            username="ana",
            password=PASSWORD,
            role=User.Role.STUDENT,
        )
        self.admin = user_model.objects.create_user(
            username="office",
            password=PASSWORD,
            role=User.Role.ADMINISTRATOR,
        )
        self.hidden = DocumentType.objects.create(
            code="old",
            name="Retired certificate",
            guidelines="No longer issued.",
            is_active=False,
        )

    def test_anonymous_user_cannot_read_the_catalog(self):
        response = self.client.get("/api/catalog/document-types/")
        self.assertEqual(response.status_code, 401)

    def test_student_sees_active_types_and_requirements(self):
        self.client.force_authenticate(self.student)
        response = self.client.get("/api/catalog/document-types/")
        self.assertEqual(response.status_code, 200)
        codes = [item["code"] for item in response.data["results"]]
        self.assertIn("COE", codes)
        self.assertIn("COG", codes)
        self.assertIn("TOR", codes)
        self.assertNotIn("OLD", codes)
        enrollment = next(item for item in response.data["results"] if item["code"] == "COE")
        descriptions = [item["description"] for item in enrollment["requirements"]]
        self.assertIn("Valid school ID", descriptions)

    def test_administrator_can_see_inactive_types_and_add_one(self):
        self.client.force_authenticate(self.admin)
        listing = self.client.get("/api/catalog/document-types/")
        codes = [item["code"] for item in listing.data["results"]]
        self.assertIn("OLD", codes)

        created = self.client.post(
            "/api/catalog/document-types/",
            {
                "code": "reg",
                "name": "Registration certificate",
                "description": "",
                "guidelines": "Claim it at the records window.",
                "is_active": True,
                "requirements": [
                    {"description": "School ID", "is_mandatory": True, "sort_order": 1}
                ],
            },
            format="json",
        )
        self.assertEqual(created.status_code, 201, created.data)
        self.assertEqual(created.data["code"], "REG")
        self.assertEqual(created.data["requirements"][0]["description"], "School ID")

    def test_student_cannot_add_a_document_type(self):
        self.client.force_authenticate(self.student)
        response = self.client.post(
            "/api/catalog/document-types/",
            {
                "code": "reg",
                "name": "Registration certificate",
                "guidelines": "Not allowed.",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_students_only_see_active_requirements(self):
        coe = DocumentType.objects.get(code="COE")
        DocumentRequirement.objects.create(
            document_type=coe,
            description="Retired proof",
            is_mandatory=False,
            is_active=False,
            sort_order=99,
        )
        self.client.force_authenticate(self.student)
        response = self.client.get("/api/catalog/document-types/")
        enrollment = next(item for item in response.data["results"] if item["code"] == "COE")
        descriptions = [item["description"] for item in enrollment["requirements"]]
        self.assertIn("Valid school ID", descriptions)
        self.assertNotIn("Retired proof", descriptions)

        self.client.force_authenticate(self.admin)
        admin_view = self.client.get("/api/catalog/document-types/")
        admin_coe = next(item for item in admin_view.data["results"] if item["code"] == "COE")
        admin_descriptions = [item["description"] for item in admin_coe["requirements"]]
        self.assertIn("Retired proof", admin_descriptions)
