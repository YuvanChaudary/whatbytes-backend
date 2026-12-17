"""Integration tests for user registration, login, and JWT authentication."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

User = get_user_model()


class RegistrationAPITests(APITestCase):
    """Tests for POST /api/auth/register/."""

    def setUp(self):
        self.url = reverse("auth-register")
        self.valid_payload = {
            "name": "Test Patient User",
            "email": "Patient.User@Example.com",
            "password": "StrongPassword123!",
        }

    def test_successful_registration_hashes_password_and_normalizes_email(self):
        response = self.client.post(self.url, self.valid_payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["message"], "User registered successfully.")
        self.assertEqual(response.data["user"]["name"], "Test Patient User")
        self.assertEqual(response.data["user"]["email"], "patient.user@example.com")
        self.assertNotIn("password", response.data)
        self.assertNotIn("password", response.data["user"])

        user = User.objects.get(email="patient.user@example.com")
        self.assertNotEqual(user.password, self.valid_payload["password"])
        self.assertTrue(user.password.startswith("pbkdf2_"))
        self.assertTrue(user.check_password(self.valid_payload["password"]))

    def test_registration_rejects_missing_and_blank_name(self):
        payload_missing = {
            "email": "user@example.com",
            "password": "StrongPassword123!",
        }
        res_missing = self.client.post(self.url, payload_missing, format="json")
        self.assertEqual(res_missing.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", res_missing.data)

        payload_blank = {
            "name": "   ",
            "email": "user@example.com",
            "password": "StrongPassword123!",
        }
        res_blank = self.client.post(self.url, payload_blank, format="json")
        self.assertEqual(res_blank.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", res_blank.data)

    def test_registration_rejects_missing_and_invalid_email(self):
        res_missing = self.client.post(
            self.url,
            {"name": "Test User", "password": "StrongPassword123!"},
            format="json",
        )
        self.assertEqual(res_missing.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", res_missing.data)

        res_invalid = self.client.post(
            self.url,
            {
                "name": "Test User",
                "email": "not-an-email",
                "password": "StrongPassword123!",
            },
            format="json",
        )
        self.assertEqual(res_invalid.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", res_invalid.data)

    def test_registration_rejects_missing_and_weak_password(self):
        res_missing = self.client.post(
            self.url,
            {"name": "Test User", "email": "user@example.com"},
            format="json",
        )
        self.assertEqual(res_missing.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", res_missing.data)

        for weak_password in ("short", "12345678", "password123"):
            res_weak = self.client.post(
                self.url,
                {
                    "name": "Test User",
                    "email": "user@example.com",
                    "password": weak_password,
                },
                format="json",
            )
            self.assertEqual(res_weak.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertIn("password", res_weak.data)

    def test_registration_rejects_duplicate_email_case_insensitively(self):
        User.objects.create_user(
            email="duplicate@example.com",
            name="Existing User",
            password="StrongPassword123!",
        )

        response = self.client.post(
            self.url,
            {
                "name": "Another User",
                "email": "DUPLICATE@Example.com",
                "password": "StrongPassword123!",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)
        self.assertEqual(User.objects.filter(email="duplicate@example.com").count(), 1)

    def test_registration_ignores_privileged_fields(self):
        payload = {
            **self.valid_payload,
            "is_staff": True,
            "is_superuser": True,
            "is_active": False,
        }
        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(email="patient.user@example.com")
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertTrue(user.is_active)


class LoginAndJWTAPITests(APITestCase):
    """Tests for login, JWT token refresh, and protected endpoint access."""

    def setUp(self):
        self.login_url = reverse("auth-login")
        self.refresh_url = reverse("auth-token-refresh")
        self.me_url = reverse("auth-me")
        self.password = "StrongPassword123!"
        self.user = User.objects.create_user(
            email="auth.user@example.com",
            name="Auth User",
            password=self.password,
        )

    def test_successful_login_returns_access_and_refresh_tokens(self):
        response = self.client.post(
            self.login_url,
            {"email": "AUTH.USER@Example.com", "password": self.password},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertNotIn("password", response.data)
        AccessToken(response.data["access"])
        RefreshToken(response.data["refresh"])

    def test_login_invalid_password_and_unknown_email_return_identical_error(self):
        res_wrong_pw = self.client.post(
            self.login_url,
            {"email": self.user.email, "password": "WrongPassword999!"},
            format="json",
        )
        res_unknown = self.client.post(
            self.login_url,
            {"email": "nobody@example.com", "password": self.password},
            format="json",
        )

        self.assertEqual(res_wrong_pw.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(res_unknown.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(res_wrong_pw.data, res_unknown.data)
        self.assertEqual(res_wrong_pw.data["detail"], "Invalid email or password.")

    def test_login_rejects_inactive_user_with_generic_error(self):
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])

        response = self.client.post(
            self.login_url,
            {"email": self.user.email, "password": self.password},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(response.data["detail"], "Invalid email or password.")

    def test_login_rejects_missing_credentials(self):
        res_no_email = self.client.post(
            self.login_url, {"password": self.password}, format="json"
        )
        res_no_password = self.client.post(
            self.login_url, {"email": self.user.email}, format="json"
        )
        res_empty = self.client.post(self.login_url, {}, format="json")

        self.assertEqual(res_no_email.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", res_no_email.data)
        self.assertEqual(res_no_password.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", res_no_password.data)
        self.assertEqual(res_empty.status_code, status.HTTP_400_BAD_REQUEST)

    def test_token_refresh_with_valid_refresh_token(self):
        login_res = self.client.post(
            self.login_url,
            {"email": self.user.email, "password": self.password},
            format="json",
        )
        refresh_token = login_res.data["refresh"]

        refresh_res = self.client.post(
            self.refresh_url, {"refresh": refresh_token}, format="json"
        )
        self.assertEqual(refresh_res.status_code, status.HTTP_200_OK)
        self.assertIn("access", refresh_res.data)
        AccessToken(refresh_res.data["access"])

    def test_token_refresh_rejects_invalid_missing_and_expired_tokens(self):
        res_invalid = self.client.post(
            self.refresh_url, {"refresh": "invalid.jwt.token"}, format="json"
        )
        self.assertEqual(res_invalid.status_code, status.HTTP_401_UNAUTHORIZED)

        res_missing = self.client.post(self.refresh_url, {}, format="json")
        self.assertEqual(res_missing.status_code, status.HTTP_400_BAD_REQUEST)

        expired_refresh = RefreshToken.for_user(self.user)
        expired_refresh.set_exp(lifetime=timedelta(seconds=-10))
        res_expired = self.client.post(
            self.refresh_url, {"refresh": str(expired_refresh)}, format="json"
        )
        self.assertEqual(res_expired.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_protected_endpoint_requires_valid_jwt_bearer_token(self):
        # Unauthenticated request rejected
        res_unauth = self.client.get(self.me_url)
        self.assertEqual(res_unauth.status_code, status.HTTP_401_UNAUTHORIZED)

        # Malformed token rejected
        self.client.credentials(HTTP_AUTHORIZATION="Bearer invalid.token.value")
        res_invalid = self.client.get(self.me_url)
        self.assertEqual(res_invalid.status_code, status.HTTP_401_UNAUTHORIZED)

        # Expired access token rejected
        expired_access = AccessToken.for_user(self.user)
        expired_access.set_exp(lifetime=timedelta(seconds=-10))
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {expired_access}")
        res_expired = self.client.get(self.me_url)
        self.assertEqual(res_expired.status_code, status.HTTP_401_UNAUTHORIZED)

        # Valid access token accepted
        login_res = self.client.post(
            self.login_url,
            {"email": self.user.email, "password": self.password},
            format="json",
        )
        access_token = login_res.data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token}")
        res_valid = self.client.get(self.me_url)
        self.assertEqual(res_valid.status_code, status.HTTP_200_OK)
        self.assertEqual(
            res_valid.data,
            {
                "id": self.user.id,
                "name": self.user.name,
                "email": self.user.email,
            },
        )
