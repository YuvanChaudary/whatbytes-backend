"""Django admin configuration for Doctor records."""

from django.contrib import admin

from .models import Doctor


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    """Admin interface for managing Doctor records."""

    list_display = (
        "id",
        "name",
        "specialization",
        "email",
        "phone_number",
        "user",
        "created_at",
    )
    list_filter = ("specialization", "created_at")
    search_fields = ("name", "specialization", "email", "phone_number", "user__email")
    readonly_fields = ("created_at", "updated_at")
