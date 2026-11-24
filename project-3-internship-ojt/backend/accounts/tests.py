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

    def test_register_creates_intern(self):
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

    def test_me_requires_auth(self):
        response = self.client.get(reverse("api-me"))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
