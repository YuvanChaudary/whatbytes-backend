"""API views for authenticated Doctor CRUD management."""

from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from .models import Doctor
from .serializers import DoctorSerializer


class DoctorViewSet(viewsets.ModelViewSet):
    """CRUD endpoints for doctor profiles scoped to the authenticated owner."""

    serializer_class = DoctorSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "put", "patch", "delete", "head", "options"]

    def get_queryset(self):
        """Restrict doctor records to those owned by the authenticated user."""
        return Doctor.objects.filter(user=self.request.user).select_related("user")

    def perform_create(self, serializer):
        """Bind newly created doctor records to the authenticated user."""
        serializer.save(user=self.request.user)
