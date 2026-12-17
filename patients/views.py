"""API views for authenticated Patient CRUD management."""

from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from .models import Patient
from .serializers import PatientSerializer


class PatientViewSet(viewsets.ModelViewSet):
    """CRUD endpoints for patient records scoped to the authenticated owner."""

    serializer_class = PatientSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "put", "patch", "delete", "head", "options"]

    def get_queryset(self):
        """Restrict patient records to those owned by the authenticated user."""
        return Patient.objects.filter(user=self.request.user).select_related("user")

    def perform_create(self, serializer):
        """Bind newly created patient records to the authenticated user."""
        serializer.save(user=self.request.user)
