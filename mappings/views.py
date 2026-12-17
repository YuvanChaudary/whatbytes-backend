"""API views for Patient-Doctor mapping management."""

from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from patients.models import Patient

from .models import PatientDoctorMapping
from .serializers import MappingCreateSerializer, MappingReadSerializer


def _owned_mappings_queryset(user):
    """Return mappings where both patient and doctor belong to the given user."""
    return PatientDoctorMapping.objects.filter(
        patient__user=user,
        doctor__user=user,
    ).select_related("patient", "doctor")


class MappingListCreateView(APIView):
    """List all owned mappings or assign an owned doctor to an owned patient."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Return all patient-doctor mappings owned by the authenticated user."""
        mappings = _owned_mappings_queryset(request.user)
        serializer = MappingReadSerializer(mappings, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        """Assign an owned doctor to an owned patient."""
        serializer = MappingCreateSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        mapping = serializer.save()
        return Response(
            MappingReadSerializer(mapping).data,
            status=status.HTTP_201_CREATED,
        )


class MappingDetailView(APIView):
    """Retrieve mappings for an owned patient (GET) or delete a mapping (DELETE)."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        """Return all doctor assignments for a specific owned patient (pk = patient_id)."""
        patient = get_object_or_404(
            Patient.objects.filter(user=request.user),
            pk=pk,
        )
        mappings = _owned_mappings_queryset(request.user).filter(patient=patient)
        serializer = MappingReadSerializer(mappings, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def delete(self, request, pk):
        """Remove a specific mapping (pk = mapping_id) without deleting patient or doctor."""
        mapping = get_object_or_404(
            _owned_mappings_queryset(request.user),
            pk=pk,
        )
        mapping.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
