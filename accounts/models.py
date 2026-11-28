import secrets

from django.conf import settings
from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models
from django.utils import timezone


class AppUserManager(UserManager):
    """Superusers (e.g. from `createsuperuser`) always get the ADMIN role."""

    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields["role"] = User.Role.ADMIN
        return super().create_superuser(username, email, password, **extra_fields)


class User(AbstractUser):
    class Role(models.TextChoices):
        STUDENT = "STUDENT", "Student"
        FACULTY = "FACULTY", "Faculty"
        ADMIN = "ADMIN", "Admin"

    role = models.CharField(max_length=10, choices=Role, default=Role.STUDENT)
    suspended_until = models.DateTimeField(null=True, blank=True)

    # Accounts don't use email, so `createsuperuser` shouldn't ask for one.
    REQUIRED_FIELDS = []

    objects = AppUserManager()

    @property
    def is_suspended(self):
        """True while a suspension end time is set and still in the future."""
        return (
            self.suspended_until is not None and self.suspended_until > timezone.now()
        )


def generate_invite_code():
    """A short, unguessable code the Admin can hand to a faculty member."""
    return secrets.token_urlsafe(9)


class InviteCode(models.Model):
    """One-time code that turns a signup into a Faculty account. No expiry."""

    code = models.CharField(
        max_length=32, unique=True, default=generate_invite_code, editable=False
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="invite_codes_created",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    used_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="invite_codes_used",
    )
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-pk"]

    def __str__(self):
        return self.code

    @property
    def is_used(self):
        return self.used_at is not None
