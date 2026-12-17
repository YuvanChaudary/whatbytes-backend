"""PostgreSQL integration tests for Patient-Doctor mapping APIs."""

from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from doctors.models import Doctor
from patients.models import Patient

from .models import PatientDoctorMapping

User = get_user_model()


class PatientDoctorMappingAPITests(APITestCase):
    """Test suite for /api/mappings/ endpoints, constraints, and ownership."""

    def setUp(self):
        self.list_create_url = reverse("mapping-list-create")
        self.user_a = User.objects.create_user(
            email="map.owner.a@example.com",
            name="Mapping Owner A",
            password="StrongPassword123!",
        )
        self.user_b = User.objects.create_user(
            email="map.owner.b@example.com",
            name="Mapping Owner B",
            password="StrongPassword123!",
        )
        self.token_a = str(RefreshToken.for_user(self.user_a).access_token)
        self.token_b = str(RefreshToken.for_user(self.user_b).access_token)

        self.patient_a1 = Patient.objects.create(
            user=self.user_a,
            name="Aarav Sharma",
            age=34,
            gender=Patient.Gender.MALE,
            address="12 MG Road",
            phone_number="+91 98765-43210",
        )
        self.patient_a2 = Patient.objects.create(
            user=self.user_a,
            name="Diya Verma",
            age=27,
            gender=Patient.Gender.FEMALE,
            address="45 Park St",
            phone_number="+91 98765-43211",
        )
        self.patient_b1 = Patient.objects.create(
            user=self.user_b,
            name="Rohan Kapoor",
            age=41,
            gender=Patient.Gender.MALE,
            address="99 Lake Rd",
            phone_number="+91 91234-56789",
        )

        self.doctor_a1 = Doctor.objects.create(
            user=self.user_a,
            name="Dr. Meera Nair",
            specialization="Cardiology",
            email="meera@hospital.com",
            phone_number="+91 98765-00001",
        )
        self.doctor_a2 = Doctor.objects.create(
            user=self.user_a,
            name="Dr. Kabir Sen",
            specialization="Neurology",
            email="kabir@hospital.com",
            phone_number="+91 98765-00002",
        )
        self.doctor_b1 = Doctor.objects.create(
            user=self.user_b,
            name="Dr. Elena Roy",
            specialization="Pediatrics",
            email="elena@hospital.com",
            phone_number="+91 91234-00003",
        )

    def _auth_as(self, token):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def test_unauthenticated_requests_are_rejected(self):
        mapping = PatientDoctorMapping.objects.create(
            patient=self.patient_a1,
            doctor=self.doctor_a1,
        )
        patient_mappings_url = reverse("mapping-detail", args=[self.patient_a1.id])
        delete_mapping_url = reverse("mapping-detail", args=[mapping.id])

        self.assertEqual(
            self.client.get(self.list_create_url).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.post(
                self.list_create_url,
                {"patient": self.patient_a1.id, "doctor": self.doctor_a1.id},
                format="json",
            ).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.get(patient_mappings_url).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.delete(delete_mapping_url).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_successful_patient_doctor_assignment(self):
        self._auth_as(self.token_a)
        response = self.client.post(
            self.list_create_url,
            {"patient": self.patient_a1.id, "doctor": self.doctor_a1.id},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["patient"], self.patient_a1.id)
        self.assertEqual(response.data["doctor"], self.doctor_a1.id)
        self.assertEqual(response.data["patient_details"]["name"], "Aarav Sharma")
        self.assertEqual(response.data["doctor_details"]["name"], "Dr. Meera Nair")
        self.assertEqual(
            response.data["doctor_details"]["specialization"], "Cardiology"
        )
        self.assertIn("created_at", response.data)
        self.assertEqual(PatientDoctorMapping.objects.count(), 1)

    def test_missing_or_invalid_patient_and_doctor_ids(self):
        self._auth_as(self.token_a)

        res_missing_patient = self.client.post(
            self.list_create_url, {"doctor": self.doctor_a1.id}, format="json"
        )
        self.assertEqual(
            res_missing_patient.status_code, status.HTTP_400_BAD_REQUEST
        )
        self.assertIn("patient", res_missing_patient.data)

        res_missing_doctor = self.client.post(
            self.list_create_url, {"patient": self.patient_a1.id}, format="json"
        )
        self.assertEqual(res_missing_doctor.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("doctor", res_missing_doctor.data)

        res_invalid_patient = self.client.post(
            self.list_create_url,
            {"patient": 999999, "doctor": self.doctor_a1.id},
            format="json",
        )
        self.assertEqual(
            res_invalid_patient.status_code, status.HTTP_400_BAD_REQUEST
        )
        self.assertIn("patient", res_invalid_patient.data)

        res_invalid_doctor = self.client.post(
            self.list_create_url,
            {"patient": self.patient_a1.id, "doctor": 999999},
            format="json",
        )
        self.assertEqual(res_invalid_doctor.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("doctor", res_invalid_doctor.data)

    def test_cross_user_patient_or_doctor_assignment_rejected(self):
        self._auth_as(self.token_a)

        res_cross_patient = self.client.post(
            self.list_create_url,
            {"patient": self.patient_b1.id, "doctor": self.doctor_a1.id},
            format="json",
        )
        self.assertEqual(res_cross_patient.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("patient", res_cross_patient.data)

        res_cross_doctor = self.client.post(
            self.list_create_url,
            {"patient": self.patient_a1.id, "doctor": self.doctor_b1.id},
            format="json",
        )
        self.assertEqual(res_cross_doctor.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("doctor", res_cross_doctor.data)
        self.assertEqual(PatientDoctorMapping.objects.count(), 0)

    def test_duplicate_mapping_rejected_at_api_and_database_levels(self):
        self._auth_as(self.token_a)
        payload = {"patient": self.patient_a1.id, "doctor": self.doctor_a1.id}

        first = self.client.post(self.list_create_url, payload, format="json")
        self.assertEqual(first.status_code, status.HTTP_201_CREATED)

        duplicate = self.client.post(self.list_create_url, payload, format="json")
        self.assertEqual(duplicate.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(PatientDoctorMapping.objects.count(), 1)

        with self.assertRaises(IntegrityError):
            PatientDoctorMapping.objects.create(
                patient=self.patient_a1,
                doctor=self.doctor_a1,
            )

    def test_list_mappings_is_isolated_between_users(self):
        mapping_a = PatientDoctorMapping.objects.create(
            patient=self.patient_a1, doctor=self.doctor_a1
        )
        mapping_b = PatientDoctorMapping.objects.create(
            patient=self.patient_b1, doctor=self.doctor_b1
        )

        self._auth_as(self.token_a)
        res_a = self.client.get(self.list_create_url)
        self.assertEqual(res_a.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_a.data), 1)
        self.assertEqual(res_a.data[0]["id"], mapping_a.id)
        self.assertEqual(res_a.data[0]["patient_details"]["name"], "Aarav Sharma")
        self.assertEqual(res_a.data[0]["doctor_details"]["name"], "Dr. Meera Nair")

        self._auth_as(self.token_b)
        res_b = self.client.get(self.list_create_url)
        self.assertEqual(res_b.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_b.data), 1)
        self.assertEqual(res_b.data[0]["id"], mapping_b.id)

    def test_get_doctors_for_specific_owned_patient_and_reject_other_user(self):
        PatientDoctorMapping.objects.create(
            patient=self.patient_a1, doctor=self.doctor_a1
        )
        PatientDoctorMapping.objects.create(
            patient=self.patient_a1, doctor=self.doctor_a2
        )
        PatientDoctorMapping.objects.create(
            patient=self.patient_a2, doctor=self.doctor_a1
        )

        url_a1 = reverse("mapping-detail", args=[self.patient_a1.id])
        self._auth_as(self.token_a)
        res_a1 = self.client.get(url_a1)
        self.assertEqual(res_a1.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_a1.data), 2)
        doctor_names = {item["doctor_details"]["name"] for item in res_a1.data}
        self.assertEqual(doctor_names, {"Dr. Meera Nair", "Dr. Kabir Sen"})

        # User B cannot view mappings for User A's patient
        self._auth_as(self.token_b)
        res_cross = self.client.get(url_a1)
        self.assertEqual(res_cross.status_code, status.HTTP_404_NOT_FOUND)

        # Nonexistent patient returns 404
        self._auth_as(self.token_a)
        res_missing = self.client.get(reverse("mapping-detail", args=[999999]))
        self.assertEqual(res_missing.status_code, status.HTTP_404_NOT_FOUND)

    def test_delete_mapping_preserves_patient_and_doctor_and_blocks_other_user(self):
        mapping = PatientDoctorMapping.objects.create(
            patient=self.patient_a1, doctor=self.doctor_a1
        )
        delete_url = reverse("mapping-detail", args=[mapping.id])

        # User B cannot delete User A's mapping
        self._auth_as(self.token_b)
        res_other_delete = self.client.delete(delete_url)
        self.assertEqual(res_other_delete.status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(PatientDoctorMapping.objects.filter(id=mapping.id).exists())

        # Owner can delete mapping, leaving Patient and Doctor intact
        self._auth_as(self.token_a)
        res_owner_delete = self.client.delete(delete_url)
        self.assertEqual(res_owner_delete.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(PatientDoctorMapping.objects.filter(id=mapping.id).exists())
        self.assertTrue(Patient.objects.filter(id=self.patient_a1.id).exists())
        self.assertTrue(Doctor.objects.filter(id=self.doctor_a1.id).exists())
