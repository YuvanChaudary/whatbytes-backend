"""Project-level API views."""

from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


class HealthCheckView(APIView):
    """Lightweight health-check endpoint confirming that Django and DRF are running."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        """Return API health status without querying the database."""
        return Response(
            {
                "status": "healthy",
                "message": "Healthcare API is running",
            },
            status=status.HTTP_200_OK,
        )
