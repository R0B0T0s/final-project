from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import AccountReport, InviteCode, User


@admin.register(User)
class AppUserAdmin(UserAdmin):
    """Superuser-only debugging view; app workflows never go through here."""

    list_display = ("username", "role", "suspended_until", "is_staff")
    list_filter = ("role", "is_staff", "is_superuser")
    fieldsets = UserAdmin.fieldsets + (
        ("Lost and Found", {"fields": ("role", "suspended_until")}),
    )


@admin.register(InviteCode)
class InviteCodeAdmin(admin.ModelAdmin):
    list_display = ("code", "created_by", "created_at", "used_by", "used_at")
    readonly_fields = ("code", "created_at")


@admin.register(AccountReport)
class AccountReportAdmin(admin.ModelAdmin):
    list_display = ("reported", "reporter", "status", "duration", "created_at")
    list_filter = ("status",)
