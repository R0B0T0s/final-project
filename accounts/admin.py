from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class AppUserAdmin(UserAdmin):
    """Superuser-only debugging view; app workflows never go through here."""

    list_display = ("username", "role", "suspended_until", "is_staff")
    list_filter = ("role", "is_staff", "is_superuser")
    fieldsets = UserAdmin.fieldsets + (
        ("Lost and Found", {"fields": ("role", "suspended_until")}),
    )
