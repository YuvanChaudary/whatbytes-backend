"""Database models for patient management."""

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models

phone_number_validator = RegexValidator(
    regex=r"^\+?[0-9\-\s()]{7,20}$",
    message="Phone number must be 7-20 characters using digits, spaces, parentheses, hyphens, or an optional leading '+'.",
)


class Patient(models.Model):
    """Patient record owned and managed by an authenticated user."""

    class Gender(models.TextChoices):
        MALE = "male", "Male"
        FEMALE = "female", "Female"
        OTHER = "other", "Other"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="patients",
    )
    name = models.CharField(max_length=255)
    age = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(150)]
    )
    gender = models.CharField(max_length=16, choices=Gender.choices)
    address = models.TextField()
    phone_number = models.CharField(
        max_length=20,
        validators=[phone_number_validator],
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "patients"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} ({self.user.email})"
