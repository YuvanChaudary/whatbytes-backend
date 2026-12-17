"""Serializers for Patient-Doctor mapping creation and representation."""

from django.db import IntegrityError
from rest_framework import serializers

from doctors.models import Doctor
from patients.models import Patient

from .models import PatientDoctorMapping


class MappingPatientSummarySerializer(serializers.ModelSerializer):
    """Compact read-only representation of an assigned patient."""

    class Meta:
        model = Patient
        fields = ("id", "name", "age", "gender", "phone_number")
        read_only_fields = fields


class MappingDoctorSummarySerializer(serializers.ModelSerializer):
    """Compact read-only representation of an assigned doctor."""

    class Meta:
        model = Doctor
        fields = ("id", "name", "specialization", "email", "phone_number")
        read_only_fields = fields


class MappingReadSerializer(serializers.ModelSerializer):
    """Read-only mapping representation with nested patient and doctor details."""

    patient = serializers.PrimaryKeyRelatedField(read_only=True)
    doctor = serializers.PrimaryKeyRelatedField(read_only=True)
    patient_details = MappingPatientSummarySerializer(source="patient", read_only=True)
    doctor_details = MappingDoctorSummarySerializer(source="doctor", read_only=True)

    class Meta:
        model = PatientDoctorMapping
        fields = (
            "id",
            "patient",
            "doctor",
            "patient_details",
            "doctor_details",
            "created_at",
        )
        read_only_fields = fields


class MappingCreateSerializer(serializers.ModelSerializer):
    """Validate ownership and uniqueness when assigning a doctor to a patient."""

    patient = serializers.PrimaryKeyRelatedField(queryset=Patient.objects.none())
    doctor = serializers.PrimaryKeyRelatedField(queryset=Doctor.objects.none())

    class Meta:
        model = PatientDoctorMapping
        fields = ("id", "patient", "doctor", "created_at")
        read_only_fields = ("id", "created_at")
        validators = []

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if request and request.user and request.user.is_authenticated:
            self.fields["patient"].queryset = Patient.objects.filter(user=request.user)
            self.fields["doctor"].queryset = Doctor.objects.filter(user=request.user)

    def validate(self, attrs):
        """Reject duplicate patient-doctor assignments."""
        patient = attrs["patient"]
        doctor = attrs["doctor"]
        if PatientDoctorMapping.objects.filter(patient=patient, doctor=doctor).exists():
            raise serializers.ValidationError(
                "This doctor is already assigned to the patient."
            )
        return attrs

    def create(self, validated_data):
        """Create the mapping while guarding against concurrent duplicates."""
        try:
            return super().create(validated_data)
        except IntegrityError:
            raise serializers.ValidationError(
                "This doctor is already assigned to the patient."
            )
