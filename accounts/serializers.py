"""Serializers for user registration and authentication."""

from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError
from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    """Safe read-only representation of a user account."""

    class Meta:
        model = User
        fields = ("id", "name", "email")
        read_only_fields = fields


class RegisterSerializer(serializers.ModelSerializer):
    """Validate and create a new user account using email, name, and password."""

    name = serializers.CharField(max_length=255)
    email = serializers.EmailField(max_length=255)
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    class Meta:
        model = User
        fields = ("id", "name", "email", "password")
        read_only_fields = ("id",)

    def validate_name(self, value):
        """Ensure name is non-empty after stripping whitespace."""
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Name cannot be blank.")
        return cleaned

    def validate_email(self, value):
        """Normalize email and reject duplicate accounts case-insensitively."""
        normalized = User.objects.normalize_email(value).strip().lower()
        if User.objects.filter(email__iexact=normalized).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return normalized

    def validate(self, attrs):
        """Run Django's configured password validators against the candidate user."""
        candidate_user = User(
            email=attrs["email"],
            name=attrs["name"],
        )
        try:
            validate_password(attrs["password"], user=candidate_user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)})
        return attrs

    def create(self, validated_data):
        """Create the user via UserManager so password hashing and normalization apply."""
        try:
            return User.objects.create_user(
                email=validated_data["email"],
                name=validated_data["name"],
                password=validated_data["password"],
            )
        except IntegrityError:
            raise serializers.ValidationError(
                {"email": ["A user with this email already exists."]}
            )


class LoginSerializer(serializers.Serializer):
    """Validate login credentials against the custom email-based User model."""

    email = serializers.EmailField(max_length=255)
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        """Authenticate user without revealing whether the email exists."""
        normalized_email = User.objects.normalize_email(attrs["email"]).strip().lower()
        user = authenticate(
            request=self.context.get("request"),
            username=normalized_email,
            password=attrs["password"],
        )
        if user is None:
            raise AuthenticationFailed("Invalid email or password.")

        attrs["user"] = user
        return attrs
