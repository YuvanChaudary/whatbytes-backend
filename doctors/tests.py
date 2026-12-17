"""PostgreSQL integration tests for Doctor CRUD, validation, and ownership."""

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Doctor

User = get_user_model()


class DoctorAPITests(APITestCase):
    """Test suite for /api/doctors/ endpoints and user ownership isolation."""

    def setUp(self):
        self.list_url = reverse("doctor-list")
        self.user_a = User.objects.create_user(
            email="doc.owner.a@example.com",
            name="Doctor Owner A",
            password="StrongPassword123!",
        )
        self.user_b = User.objects.create_user(
            email="doc.owner.b@example.com",
            name="Doctor Owner B",
            password="StrongPassword123!",
        )
        self.token_a = str(RefreshToken.for_user(self.user_a).access_token)
        self.token_b = str(RefreshToken.for_user(self.user_b).access_token)

        self.valid_payload = {
            "name": "Dr. Meera Nair",
            "specialization": "Cardiology",
            "email": "Dr.Meera@Hospital.com",
            "phone_number": "+91 98765-43210",
        }

    def _auth_as(self, token):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def test_unauthenticated_requests_are_rejected(self):
        doctor = Doctor.objects.create(
            user=self.user_a,
            name="Dr. Existing",
            specialization="Neurology",
            email="existing@hospital.com",
            phone_number="9876543210",
        )
        detail_url = reverse("doctor-detail", args=[doctor.id])

        self.assertEqual(
            self.client.get(self.list_url).status_code, status.HTTP_401_UNAUTHORIZED
        )
        self.assertEqual(
            self.client.post(self.list_url, self.valid_payload, format="json").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.get(detail_url).status_code, status.HTTP_401_UNAUTHORIZED
        )
        self.assertEqual(
            self.client.put(detail_url, self.valid_payload, format="json").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.patch(detail_url, {"specialization": "Pediatrics"}, format="json").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.delete(detail_url).status_code, status.HTTP_401_UNAUTHORIZED
        )

    def test_create_doctor_success_normalizes_email_and_assigns_owner(self):
        self._auth_as(self.token_a)
        response = self.client.post(self.list_url, self.valid_payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["user"], self.user_a.id)
        self.assertEqual(response.data["name"], "Dr. Meera Nair")
        self.assertEqual(response.data["specialization"], "Cardiology")
        self.assertEqual(response.data["email"], "dr.meera@hospital.com")
        self.assertEqual(Doctor.objects.filter(user=self.user_a).count(), 1)

    def test_owner_cannot_be_set_or_changed_via_request_data(self):
        self._auth_as(self.token_a)
        create_res = self.client.post(
            self.list_url,
            {**self.valid_payload, "user": self.user_b.id},
            format="json",
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        doctor = Doctor.objects.get(id=create_res.data["id"])
        self.assertEqual(doctor.user_id, self.user_a.id)

        detail_url = reverse("doctor-detail", args=[doctor.id])
        patch_res = self.client.patch(
            detail_url,
            {"user": self.user_b.id, "specialization": "Internal Medicine"},
            format="json",
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        doctor.refresh_from_db()
        self.assertEqual(doctor.user_id, self.user_a.id)
        self.assertEqual(doctor.specialization, "Internal Medicine")

    def test_create_doctor_rejects_missing_required_fields(self):
        self._auth_as(self.token_a)
        response = self.client.post(self.list_url, {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        for field in ("name", "specialization", "email", "phone_number"):
            self.assertIn(field, response.data)

    def test_create_doctor_rejects_invalid_email_phone_and_specialization(self):
        self._auth_as(self.token_a)

        res_email = self.client.post(
            self.list_url,
            {**self.valid_payload, "email": "invalid-email"},
            format="json",
        )
        self.assertEqual(res_email.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", res_email.data)

        for invalid_phone in ("1234", "-------", "phone-abc"):
            res_phone = self.client.post(
                self.list_url,
                {**self.valid_payload, "phone_number": invalid_phone},
                format="json",
            )
            self.assertEqual(res_phone.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertIn("phone_number", res_phone.data)

        for invalid_spec in ("   ", "A", "12345", "@@@"):
            res_spec = self.client.post(
                self.list_url,
                {**self.valid_payload, "specialization": invalid_spec},
                format="json",
            )
            self.assertEqual(res_spec.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertIn("specialization", res_spec.data)

    def test_duplicate_doctor_email_rejected_per_owner_but_isolated_across_users(self):
        self._auth_as(self.token_a)
        first = self.client.post(self.list_url, self.valid_payload, format="json")
        self.assertEqual(first.status_code, status.HTTP_201_CREATED)

        dup_same_user = self.client.post(
            self.list_url,
            {**self.valid_payload, "email": "dr.meera@hospital.com"},
            format="json",
        )
        self.assertEqual(dup_same_user.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", dup_same_user.data)

        # User B can independently store a doctor with the same email without leakage
        self._auth_as(self.token_b)
        other_user_res = self.client.post(
            self.list_url, self.valid_payload, format="json"
        )
        self.assertEqual(other_user_res.status_code, status.HTTP_201_CREATED)

    def test_list_doctors_returns_only_authenticated_users_records(self):
        doctor_a = Doctor.objects.create(
            user=self.user_a,
            name="Dr. Alpha",
            specialization="Dermatology",
            email="alpha@hospital.com",
            phone_number="9876543210",
        )
        Doctor.objects.create(
            user=self.user_b,
            name="Dr. Beta",
            specialization="Orthopedics",
            email="beta@hospital.com",
            phone_number="9123456789",
        )

        self._auth_as(self.token_a)
        res_a = self.client.get(self.list_url)
        self.assertEqual(res_a.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_a.data), 1)
        self.assertEqual(res_a.data[0]["id"], doctor_a.id)
        self.assertEqual(res_a.data[0]["name"], "Dr. Alpha")

        self._auth_as(self.token_b)
        res_b = self.client.get(self.list_url)
        self.assertEqual(res_b.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_b.data), 1)
        self.assertEqual(res_b.data[0]["name"], "Dr. Beta")

    def test_retrieve_own_and_other_users_doctor(self):
        doctor_a = Doctor.objects.create(
            user=self.user_a,
            name="Dr. Private",
            specialization="Oncology",
            email="private@hospital.com",
            phone_number="9876501234",
        )
        detail_url = reverse("doctor-detail", args=[doctor_a.id])

        self._auth_as(self.token_a)
        res_owner = self.client.get(detail_url)
        self.assertEqual(res_owner.status_code, status.HTTP_200_OK)
        self.assertEqual(res_owner.data["name"], "Dr. Private")

        self._auth_as(self.token_b)
        res_other = self.client.get(detail_url)
        self.assertEqual(res_other.status_code, status.HTTP_404_NOT_FOUND)

    def test_full_and_partial_update_own_and_other_users_doctor(self):
        doctor_a = Doctor.objects.create(
            user=self.user_a,
            name="Dr. Original",
            specialization="Pediatrics",
            email="original@hospital.com",
            phone_number="9876543210",
        )
        detail_url = reverse("doctor-detail", args=[doctor_a.id])

        self._auth_as(self.token_a)
        put_payload = {
            "name": "Dr. Updated",
            "specialization": "Obstetrics & Gynecology",
            "email": "Updated@Hospital.com",
            "phone_number": "+1 415-555-0199",
        }
        put_res = self.client.put(detail_url, put_payload, format="json")
        self.assertEqual(put_res.status_code, status.HTTP_200_OK)
        self.assertEqual(put_res.data["name"], "Dr. Updated")
        self.assertEqual(put_res.data["email"], "updated@hospital.com")

        patch_res = self.client.patch(
            detail_url, {"specialization": "Neurology"}, format="json"
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data["specialization"], "Neurology")
        self.assertEqual(patch_res.data["name"], "Dr. Updated")

        self._auth_as(self.token_b)
        self.assertEqual(
            self.client.put(detail_url, put_payload, format="json").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.patch(
                detail_url, {"specialization": "Surgery"}, format="json"
            ).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        doctor_a.refresh_from_db()
        self.assertEqual(doctor_a.specialization, "Neurology")

    def test_delete_own_and_other_users_doctor(self):
        doctor_a = Doctor.objects.create(
            user=self.user_a,
            name="Dr. Delete",
            specialization="Radiology",
            email="delete@hospital.com",
            phone_number="9876543210",
        )
        detail_url = reverse("doctor-detail", args=[doctor_a.id])

        self._auth_as(self.token_b)
        res_other_delete = self.client.delete(detail_url)
        self.assertEqual(res_other_delete.status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(Doctor.objects.filter(id=doctor_a.id).exists())

        self._auth_as(self.token_a)
        res_owner_delete = self.client.delete(detail_url)
        self.assertEqual(res_owner_delete.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Doctor.objects.filter(id=doctor_a.id).exists())
