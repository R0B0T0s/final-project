import datetime
import secrets

from django.conf import settings
from django.contrib.auth.models import AbstractUser, UserManager
from django.core.exceptions import ValidationError
from django.db import models, transaction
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
    def is_permanently_suspended(self):
        """Permanent bans are stored ~100 years ahead; treat anything over
        50 years away as permanent."""
        return self.is_suspended and self.suspended_until > timezone.now() + (
            datetime.timedelta(days=365 * 50)
        )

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


class AccountReport(models.Model):
    """A user reporting another account. Each report is reviewed on its own by
    the Admin: dismissed, or the reported user is suspended."""

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        DISMISSED = "DISMISSED", "Dismissed"
        SUSPENDED = "SUSPENDED", "Suspended"

    class Duration(models.TextChoices):
        ONE_DAY = "1D", "1 day"
        SEVEN_DAYS = "7D", "7 days"
        THIRTY_DAYS = "30D", "30 days"
        PERMANENT = "PERMANENT", "Permanently"

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reports_made",
    )
    reported = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reports_received",
    )
    reason = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=10, choices=Status, default=Status.PENDING)
    duration = models.CharField(max_length=10, choices=Duration, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reports_reviewed",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["created_at", "pk"]

    def __str__(self):
        return f"Report on {self.reported} by {self.reporter}"

    LENGTHS = {
        Duration.ONE_DAY: datetime.timedelta(days=1),
        Duration.SEVEN_DAYS: datetime.timedelta(days=7),
        Duration.THIRTY_DAYS: datetime.timedelta(days=30),
        # Stored as a far-future date so one `is_suspended` check covers it.
        Duration.PERMANENT: datetime.timedelta(days=365 * 100),
    }

    @classmethod
    def file(cls, reporter, reported, reason):
        """A logged-in user reports another account. A reason is required and
        nobody can report themselves. Duplicate reports are allowed."""
        if reporter == reported:
            raise ValidationError("You can't report your own account.")
        reason = (reason or "").strip()
        if not reason:
            raise ValidationError("Please say why you're reporting this account.")
        return cls.objects.create(reporter=reporter, reported=reported, reason=reason)

    def _check_can_review(self, admin):
        if admin.role != admin.Role.ADMIN:
            raise ValidationError("Only the Admin can review reports.")
        if self.status != self.Status.PENDING:
            raise ValidationError("This report has already been reviewed.")

    def _mark_reviewed(self, admin, status, duration=""):
        self.status = status
        self.duration = duration
        self.reviewed_by = admin
        self.reviewed_at = timezone.now()
        self.save(update_fields=["status", "duration", "reviewed_by", "reviewed_at"])

    def dismiss(self, admin):
        """Admin closes the report without action."""
        self._check_can_review(admin)
        self._mark_reviewed(admin, self.Status.DISMISSED)

    def suspend(self, admin, duration):
        """Admin suspends the reported user for `duration` (a Duration).

        A new suspension never shortens one that already ends later.
        """
        self._check_can_review(admin)
        if admin == self.reported:
            raise ValidationError("You can't suspend your own account.")
        if duration not in self.LENGTHS:
            raise ValidationError("Choose how long to suspend this account.")
        user = self.reported
        new_end = timezone.now() + self.LENGTHS[duration]
        with transaction.atomic():
            # Never shorten a suspension that already ends later.
            if user.suspended_until is None or new_end > user.suspended_until:
                user.suspended_until = new_end
                user.save(update_fields=["suspended_until"])
            self._mark_reviewed(admin, self.Status.SUSPENDED, duration)
