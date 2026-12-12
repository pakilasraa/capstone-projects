from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()


class AccountsApiTests(APITestCase):
    def setUp(self):
        self.intern = User.objects.create_user(
            username="intern1",
            password="pass12345",
            role=User.Role.INTERN,
            first_name="Intern",
        )
        self.coordinator = User.objects.create_user(
            username="coord1",
            password="pass12345",
            role=User.Role.COORDINATOR,
        )

    def test_login_and_me(self):
        login = self.client.post(
            reverse("api-login"),
            {"username": "intern1", "password": "pass12345"},
            format="json",
        )
        self.assertEqual(login.status_code, status.HTTP_200_OK)
        self.assertIn("access", login.data)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        me = self.client.get(reverse("api-me"))
        self.assertEqual(me.status_code, status.HTTP_200_OK)
        self.assertEqual(me.data["role"], "intern")

    def test_public_register_is_blocked(self):
        response = self.client.post(
            reverse("api-register"),
            {
                "username": "newintern",
                "password": "Pass12345!",
                "first_name": "New",
                "last_name": "Intern",
                "email": "newintern@example.com",
                "role": "intern",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(User.objects.filter(username="newintern").exists())

    def test_coordinator_can_create_intern(self):
        login = self.client.post(
            reverse("api-login"),
            {"username": "coord1", "password": "pass12345"},
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        response = self.client.post(
            reverse("api-register"),
            {
                "username": "newintern",
                "password": "Pass12345!",
                "first_name": "New",
                "last_name": "Intern",
                "email": "newintern@example.com",
                "role": "intern",
                "student_id": "S-99",
                "course": "BSIT",
                "year_level": "4",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertTrue(User.objects.filter(username="newintern", role=User.Role.INTERN).exists())

    def test_intern_cannot_create_accounts(self):
        login = self.client.post(
            reverse("api-login"),
            {"username": "intern1", "password": "pass12345"},
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        response = self.client.post(
            reverse("api-register"),
            {
                "username": "blocked",
                "password": "Pass12345!",
                "role": "intern",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_provisioned_intern_and_supervisor_can_sign_in(self):
        for role in [User.Role.INTERN, User.Role.SUPERVISOR]:
            with self.subTest(role=role):
                self.client.force_authenticate(user=self.coordinator)
                username = f"provisioned_{role}"
                created = self.client.post(
                    reverse("api-register"),
                    {"username": username, "password": "TempPass99!", "role": role},
                    format="json",
                )
                self.assertEqual(created.status_code, status.HTTP_201_CREATED, created.data)
                self.client.force_authenticate(user=None)
                login = self.client.post(
                    reverse("api-login"),
                    {"username": username, "password": "TempPass99!"},
                    format="json",
                )
                self.assertEqual(login.status_code, status.HTTP_200_OK, login.data)
                self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
                me = self.client.get(reverse("api-me"))
                self.assertEqual(me.status_code, status.HTTP_200_OK)
                self.assertEqual(me.data["role"], role)
                self.client.credentials()

    def test_me_requires_auth(self):
        response = self.client.get(reverse("api-me"))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
