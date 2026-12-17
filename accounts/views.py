"""API views for user registration and authentication."""

from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import RegisterSerializer


class RegisterView(APIView):
    """Register a new user account with name, email, and password."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        """Validate input, create the user, and return safe account metadata."""
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        return Response(
            {
                "message": "User registered successfully.",
                "user": {
                    "id": user.id,
                    "name": user.name,
                    "email": user.email,
                },
            },
            status=status.HTTP_201_CREATED,
        )
