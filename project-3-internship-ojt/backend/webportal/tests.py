from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from internships.models import Organization, Placement

User = get_user_model()


class WebPortalTests(TestCase):
    def setUp(self):
        self.coordinator = User.objects.create_user(
            username="coordweb",
            password="pass12345",
            role=User.Role.COORDINATOR,
        )
        self.intern = User.objects.create_user(
            username="internweb",
            password="pass12345",
            role=User.Role.INTERN,
        )
        self.supervisor = User.objects.create_user(
            username="superweb",
            password="pass12345",
            role=User.Role.SUPERVISOR,
        )
        self.org = Organization.objects.create(name="Portal Org")
        Placement.objects.create(
            intern=self.intern,
            organization=self.org,
            supervisor=self.supervisor,
            required_hours=Decimal("100.00"),
            start_date=timezone.localdate() - timedelta(days=3),
            status=Placement.Status.ACTIVE,
        )

    def test_reports_requires_coordinator(self):
        self.client.login(username="internweb", password="pass12345")
        response = self.client.get(reverse("reports"))
        self.assertIn(response.status_code, (302, 403))

    def test_coordinator_can_open_reports(self):
        self.client.login(username="coordweb", password="pass12345")
        response = self.client.get(reverse("reports"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Missing submissions")

    def test_coordinator_can_add_organization_and_site(self):
        self.client.login(username="coordweb", password="pass12345")
        created = self.client.post(
            reverse("organizations"),
            {
                "name": "New Partner",
                "address": "Main St",
                "contact_person": "Alex",
                "contact_email": "alex@example.com",
                "contact_phone": "0917",
            },
        )
        self.assertEqual(created.status_code, 302)
        org = Organization.objects.get(name="New Partner")
        site = self.client.post(
            reverse("organizations"),
            {
                "action": "add_site",
                "organization_id": org.id,
                "site_name": "HQ",
                "site_city": "Manila",
                "site_address": "Makati",
            },
        )
        self.assertEqual(site.status_code, 302)
        self.assertTrue(org.sites.filter(name="HQ").exists())

    def test_coordinator_can_update_organization(self):
        self.client.login(username="coordweb", password="pass12345")
        response = self.client.post(
            reverse("organizations"),
            {
                "action": "update_org",
                "organization_id": self.org.id,
                "name": "Portal Org Updated",
                "address": "Updated St",
                "contact_person": "Rae",
                "contact_email": "rae@example.com",
                "contact_phone": "0999",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.org.refresh_from_db()
        self.assertEqual(self.org.name, "Portal Org Updated")
        self.assertEqual(self.org.contact_person, "Rae")

    def test_coordinator_can_update_placement(self):
        self.client.login(username="coordweb", password="pass12345")
        placement = Placement.objects.get(intern=self.intern)
        response = self.client.post(
            reverse("placements"),
            {
                "placement_id": placement.id,
                "intern": self.intern.id,
                "organization": self.org.id,
                "supervisor": self.supervisor.id,
                "required_hours": "240",
                "start_date": "2026-01-15",
                "position_title": "QA Intern",
                "status": "completed",
            },
        )
        self.assertEqual(response.status_code, 302)
        placement.refresh_from_db()
        self.assertEqual(placement.position_title, "QA Intern")
        self.assertEqual(placement.status, Placement.Status.COMPLETED)
        self.assertEqual(str(placement.required_hours), "240.00")

    def test_users_requires_coordinator(self):
        self.client.login(username="internweb", password="pass12345")
        response = self.client.get(reverse("users"))
        self.assertIn(response.status_code, (302, 403))

    def test_coordinator_can_create_intern_account(self):
        self.client.login(username="coordweb", password="pass12345")
        response = self.client.post(
            reverse("users"),
            {
                "action": "create_user",
                "role": "intern",
                "username": "portalintern",
                "password": "TempPass99",
                "first_name": "Portal",
                "last_name": "Intern",
                "email": "portalintern@example.com",
                "student_id": "S-100",
                "course": "BSIT",
                "year_level": "4",
            },
        )
        self.assertEqual(response.status_code, 302)
        created = User.objects.get(username="portalintern")
        self.assertEqual(created.role, User.Role.INTERN)
        self.assertEqual(created.student_id, "S-100")
        self.assertTrue(created.check_password("TempPass99"))
        self.client.logout()
        login = self.client.post(
            reverse("api-login"),
            {"username": "portalintern", "password": "TempPass99"},
        )
        self.assertEqual(login.status_code, 200)
        self.assertIn("access", login.json())
        self.assertEqual(login.json()["user"]["role"], User.Role.INTERN)
