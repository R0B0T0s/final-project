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
