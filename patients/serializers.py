"""Serializers for Patient CRUD validation and representation."""

import re

from rest_framework import serializers

from .models import Patient, phone_number_validator


class NormalizedChoiceField(serializers.ChoiceField):
    """ChoiceField that normalizes string inputs to stripped lowercase."""

    def to_internal_value(self, data):
        if isinstance(data, str):
            data = data.strip().lower()
        return super().to_internal_value(data)


class PatientSerializer(serializers.ModelSerializer):
    """Validate and serialize Patient records with strict field-level checks."""

    user = serializers.PrimaryKeyRelatedField(read_only=True)
    name = serializers.CharField(max_length=255)
    age = serializers.IntegerField(min_value=1, max_value=150)
    gender = NormalizedChoiceField(choices=Patient.Gender.choices)
    address = serializers.CharField()
    phone_number = serializers.CharField(max_length=20)

    class Meta:
        model = Patient
        fields = (
            "id",
            "user",
            "name",
            "age",
            "gender",
            "address",
            "phone_number",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "user", "created_at", "updated_at")

    def validate_name(self, value):
        """Ensure patient name is non-empty after stripping whitespace."""
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Patient name cannot be blank.")
        return cleaned

    def validate_address(self, value):
        """Ensure patient address is non-empty after stripping whitespace."""
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Address cannot be blank.")
        return cleaned

    def validate_phone_number(self, value):
        """Validate phone number characters and require 7 to 15 digits."""
        cleaned = value.strip()
        phone_number_validator(cleaned)
        digits = re.sub(r"\D", "", cleaned)
        if not (7 <= len(digits) <= 15):
            raise serializers.ValidationError(
                "Phone number must contain between 7 and 15 digits."
            )
        return cleaned
