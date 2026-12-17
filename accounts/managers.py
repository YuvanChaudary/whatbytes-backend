"""Custom user manager for email-based authentication."""

from django.contrib.auth.base_user import BaseUserManager


class UserManager(BaseUserManager):
    """Manager for the custom User model using email as the unique identifier."""

    def create_user(self, email, name, password=None, **extra_fields):
        """Create and save a regular user with the given email, name, and password."""
        if not email:
            raise ValueError("The Email field must be set.")
        if not name or not name.strip():
            raise ValueError("The Name field must be set.")

        normalized_email = self.normalize_email(email).strip().lower()
        user = self.model(
            email=normalized_email,
            name=name.strip(),
            **extra_fields,
        )
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, name, password=None, **extra_fields):
        """Create and save a superuser with elevated permissions."""
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")
        if not password:
            raise ValueError("Superuser must have a password.")

        return self.create_user(
            email=email,
            name=name,
            password=password,
            **extra_fields,
        )
