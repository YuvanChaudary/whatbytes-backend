"""API views for user registration and authentication."""

from django.contrib.auth.models import update_last_login
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import RefreshToken

from .serializers import LoginSerializer, RegisterSerializer, UserSerializer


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
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    """Authenticate an existing user and issue JWT access and refresh tokens."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def get_authenticate_header(self, request):
        """Ensure AuthenticationFailed returns HTTP 401 instead of 403."""
        return 'Bearer realm="api"'

    def post(self, request):
        """Validate email and password and return a JWT token pair."""
        serializer = LoginSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]

        refresh = RefreshToken.for_user(user)
        if api_settings.UPDATE_LAST_LOGIN:
            update_last_login(None, user)

        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
            },
            status=status.HTTP_200_OK,
        )


class CurrentUserView(APIView):
    """Return the currently authenticated user's safe profile details."""

    def get(self, request):
        """Verify JWT authentication defaults and return current user details."""
        return Response(UserSerializer(request.user).data, status=status.HTTP_200_OK)
