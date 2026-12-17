"""PostgreSQL integration tests for Patient CRUD, validation, and ownership."""

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Patient

User = get_user_model()


class PatientAPITests(APITestCase):
    """Test suite for /api/patients/ endpoints and user ownership isolation."""

    def setUp(self):
        self.list_url = reverse("patient-list")
        self.user_a = User.objects.create_user(
            email="owner.a@example.com",
            name="Owner A",
            password="StrongPassword123!",
        )
        self.user_b = User.objects.create_user(
            email="owner.b@example.com",
            name="Owner B",
            password="StrongPassword123!",
        )
        self.token_a = str(RefreshToken.for_user(self.user_a).access_token)
        self.token_b = str(RefreshToken.for_user(self.user_b).access_token)

        self.valid_payload = {
            "name": "Aarav Sharma",
            "age": 34,
            "gender": "Male",
            "address": "12 MG Road, Bengaluru",
            "phone_number": "+91 98765-43210",
        }

    def _auth_as(self, token):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def test_unauthenticated_requests_are_rejected(self):
        patient = Patient.objects.create(
            user=self.user_a,
            name="Existing Patient",
            age=40,
            gender=Patient.Gender.FEMALE,
            address="100 Main St",
            phone_number="9876543210",
        )
        detail_url = reverse("patient-detail", args=[patient.id])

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
            self.client.patch(detail_url, {"age": 41}, format="json").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.delete(detail_url).status_code, status.HTTP_401_UNAUTHORIZED
        )

    def test_create_patient_success_assigns_authenticated_owner(self):
        self._auth_as(self.token_a)
        response = self.client.post(self.list_url, self.valid_payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["user"], self.user_a.id)
        self.assertEqual(response.data["name"], "Aarav Sharma")
        self.assertEqual(response.data["age"], 34)
        self.assertEqual(response.data["gender"], "male")
        self.assertEqual(Patient.objects.filter(user=self.user_a).count(), 1)

    def test_owner_cannot_be_set_or_changed_via_request_data(self):
        self._auth_as(self.token_a)
        create_payload = {**self.valid_payload, "user": self.user_b.id}
        create_res = self.client.post(self.list_url, create_payload, format="json")

        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        patient = Patient.objects.get(id=create_res.data["id"])
        self.assertEqual(patient.user_id, self.user_a.id)

        detail_url = reverse("patient-detail", args=[patient.id])
        patch_res = self.client.patch(
            detail_url, {"user": self.user_b.id, "age": 35}, format="json"
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        patient.refresh_from_db()
        self.assertEqual(patient.user_id, self.user_a.id)
        self.assertEqual(patient.age, 35)

    def test_create_patient_rejects_missing_required_fields(self):
        self._auth_as(self.token_a)
        response = self.client.post(self.list_url, {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        for field in ("name", "age", "gender", "address", "phone_number"):
            self.assertIn(field, response.data)

    def test_create_patient_rejects_invalid_age_gender_and_phone(self):
        self._auth_as(self.token_a)

        for invalid_age in (0, -3, 151, "not-a-number"):
            res = self.client.post(
                self.list_url,
                {**self.valid_payload, "age": invalid_age},
                format="json",
            )
            self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertIn("age", res.data)

        res_gender = self.client.post(
            self.list_url,
            {**self.valid_payload, "gender": "unknown"},
            format="json",
        )
        self.assertEqual(res_gender.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("gender", res_gender.data)

        for invalid_phone in ("123", "-------", "abc-1234567"):
            res_phone = self.client.post(
                self.list_url,
                {**self.valid_payload, "phone_number": invalid_phone},
                format="json",
            )
            self.assertEqual(res_phone.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertIn("phone_number", res_phone.data)

    def test_list_patients_returns_only_authenticated_users_records(self):
        patient_a = Patient.objects.create(
            user=self.user_a,
            name="Patient A",
            age=28,
            gender=Patient.Gender.FEMALE,
            address="Addr A",
            phone_number="9876543210",
        )
        Patient.objects.create(
            user=self.user_b,
            name="Patient B",
            age=52,
            gender=Patient.Gender.MALE,
            address="Addr B",
            phone_number="9123456789",
        )

        self._auth_as(self.token_a)
        res_a = self.client.get(self.list_url)
        self.assertEqual(res_a.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_a.data), 1)
        self.assertEqual(res_a.data[0]["id"], patient_a.id)
        self.assertEqual(res_a.data[0]["name"], "Patient A")

        self._auth_as(self.token_b)
        res_b = self.client.get(self.list_url)
        self.assertEqual(res_b.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_b.data), 1)
        self.assertEqual(res_b.data[0]["name"], "Patient B")

    def test_retrieve_own_and_other_users_patient(self):
        patient_a = Patient.objects.create(
            user=self.user_a,
            name="Private Patient",
            age=45,
            gender=Patient.Gender.OTHER,
            address="Private Addr",
            phone_number="9876501234",
        )
        detail_url = reverse("patient-detail", args=[patient_a.id])

        self._auth_as(self.token_a)
        res_owner = self.client.get(detail_url)
        self.assertEqual(res_owner.status_code, status.HTTP_200_OK)
        self.assertEqual(res_owner.data["name"], "Private Patient")

        self._auth_as(self.token_b)
        res_other = self.client.get(detail_url)
        self.assertEqual(res_other.status_code, status.HTTP_404_NOT_FOUND)

    def test_full_and_partial_update_own_and_other_users_patient(self):
        patient_a = Patient.objects.create(
            user=self.user_a,
            name="Original Name",
            age=30,
            gender=Patient.Gender.MALE,
            address="Original Address",
            phone_number="9876543210",
        )
        detail_url = reverse("patient-detail", args=[patient_a.id])

        self._auth_as(self.token_a)
        put_payload = {
            "name": "Updated Name",
            "age": 31,
            "gender": "female",
            "address": "Updated Address",
            "phone_number": "+1 415-555-0199",
        }
        put_res = self.client.put(detail_url, put_payload, format="json")
        self.assertEqual(put_res.status_code, status.HTTP_200_OK)
        self.assertEqual(put_res.data["name"], "Updated Name")
        self.assertEqual(put_res.data["gender"], "female")

        patch_res = self.client.patch(detail_url, {"age": 32}, format="json")
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data["age"], 32)
        self.assertEqual(patch_res.data["name"], "Updated Name")

        self._auth_as(self.token_b)
        self.assertEqual(
            self.client.put(detail_url, put_payload, format="json").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.patch(detail_url, {"age": 99}, format="json").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        patient_a.refresh_from_db()
        self.assertEqual(patient_a.age, 32)

    def test_delete_own_and_other_users_patient(self):
        patient_a = Patient.objects.create(
            user=self.user_a,
            name="Delete Candidate",
            age=60,
            gender=Patient.Gender.MALE,
            address="Some Street",
            phone_number="9876543210",
        )
        detail_url = reverse("patient-detail", args=[patient_a.id])

        self._auth_as(self.token_b)
        res_other_delete = self.client.delete(detail_url)
        self.assertEqual(res_other_delete.status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(Patient.objects.filter(id=patient_a.id).exists())

        self._auth_as(self.token_a)
        res_owner_delete = self.client.delete(detail_url)
        self.assertEqual(res_owner_delete.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Patient.objects.filter(id=patient_a.id).exists())
