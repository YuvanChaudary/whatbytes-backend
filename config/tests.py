"""Unit tests for project-level endpoints and configuration."""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase
from rest_framework import status
from rest_framework.test import APIClient


class HealthCheckEndpointTests(SimpleTestCase):
    """Verify the Phase 1 health-check endpoint and core setup."""

    def test_health_check_returns_healthy_status(self):
        """GET /api/health/ should return HTTP 200 with expected JSON payload."""
        client = APIClient()
        response = client.get("/api/health/", HTTP_HOST="localhost")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.json(),
            {
                "status": "healthy",
                "message": "Healthcare API is running",
            },
        )

    def test_custom_user_model_configuration(self):
        """Verify AUTH_USER_MODEL points to accounts.User and uses email login."""
        user_model = get_user_model()
        self.assertEqual(settings.AUTH_USER_MODEL, "accounts.User")
        self.assertEqual(user_model.USERNAME_FIELD, "email")
        self.assertEqual(user_model.REQUIRED_FIELDS, ["name"])

        user = user_model(email="test@example.com", name="Test User")
        user.set_password("SecurePass123!")
        self.assertTrue(user.check_password("SecurePass123!"))
        self.assertNotEqual(user.password, "SecurePass123!")
