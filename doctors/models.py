"""Database models for doctor management."""

from django.conf import settings
from django.db import models

from config.validators import phone_number_validator, specialization_validator


class Doctor(models.Model):
    """Doctor profile owned and managed by an authenticated user."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="doctors",
    )
    name = models.CharField(max_length=255)
    specialization = models.CharField(
        max_length=120,
        validators=[specialization_validator],
    )
    email = models.EmailField(max_length=255)
    phone_number = models.CharField(
        max_length=20,
        validators=[phone_number_validator],
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "doctors"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "email"],
                name="unique_doctor_email_per_user",
            ),
        ]
        indexes = [
            models.Index(
                fields=["user", "specialization"],
                name="doctors_user_spec_idx",
            ),
        ]

    def __str__(self):
        return f"{self.name} - {self.specialization}"
