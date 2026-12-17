"""Database models for patient-doctor assignments."""

from django.db import models

from doctors.models import Doctor
from patients.models import Patient


class PatientDoctorMapping(models.Model):
    """Associates an owned Patient with an owned Doctor."""

    patient = models.ForeignKey(
        Patient,
        on_delete=models.CASCADE,
        related_name="doctor_mappings",
    )
    doctor = models.ForeignKey(
        Doctor,
        on_delete=models.CASCADE,
        related_name="patient_mappings",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "patient_doctor_mappings"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["patient", "doctor"],
                name="unique_patient_doctor_mapping",
            ),
        ]
        indexes = [
            models.Index(
                fields=["patient", "created_at"],
                name="mappings_patient_created_idx",
            ),
        ]

    def __str__(self):
        return f"{self.patient.name} -> {self.doctor.name}"
