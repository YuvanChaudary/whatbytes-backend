"""Django admin configuration for Patient records."""

from django.contrib import admin

from .models import Patient


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    """Admin interface for managing Patient records."""

    list_display = ("id", "name", "age", "gender", "phone_number", "user", "created_at")
    list_filter = ("gender", "created_at")
    search_fields = ("name", "phone_number", "user__email")
    readonly_fields = ("created_at", "updated_at")
