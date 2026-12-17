"""Serializers for Doctor CRUD validation and representation."""

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError
from rest_framework import serializers

from config.validators import clean_and_validate_phone_number, specialization_validator

from .models import Doctor


class DoctorSerializer(serializers.ModelSerializer):
    """Validate and serialize Doctor records with strict field-level checks."""

    user = serializers.PrimaryKeyRelatedField(read_only=True)
    name = serializers.CharField(max_length=255)
    specialization = serializers.CharField(max_length=120)
    email = serializers.EmailField(max_length=255)
    phone_number = serializers.CharField(max_length=20)

    class Meta:
        model = Doctor
        fields = (
            "id",
            "user",
            "name",
            "specialization",
            "email",
            "phone_number",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "user", "created_at", "updated_at")

    def validate_name(self, value):
        """Ensure doctor name is non-empty after stripping whitespace."""
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Doctor name cannot be blank.")
        return cleaned

    def validate_specialization(self, value):
        """Validate specialization text format and ensure it is non-blank."""
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Specialization cannot be blank.")
        try:
            specialization_validator(cleaned)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages)
        return cleaned

    def validate_email(self, value):
        """Normalize email and enforce per-owner uniqueness."""
        normalized = value.strip().lower()
        request = self.context.get("request")
        if request and request.user and request.user.is_authenticated:
            qs = Doctor.objects.filter(user=request.user, email__iexact=normalized)
            if self.instance is not None:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    "You already have a doctor with this email."
                )
        return normalized

    def validate_phone_number(self, value):
        """Validate phone number characters and digit count."""
        try:
            return clean_and_validate_phone_number(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages)

    def create(self, validated_data):
        """Persist doctor record while guarding against duplicate email races."""
        try:
            return super().create(validated_data)
        except IntegrityError:
            raise serializers.ValidationError(
                {"email": ["You already have a doctor with this email."]}
            )

    def update(self, instance, validated_data):
        """Update doctor record while guarding against duplicate email races."""
        try:
            return super().update(instance, validated_data)
        except IntegrityError:
            raise serializers.ValidationError(
                {"email": ["You already have a doctor with this email."]}
            )
