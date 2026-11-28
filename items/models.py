from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.urls import reverse
from django.utils import timezone

MAX_PHOTO_BYTES = 5 * 1024 * 1024


def validate_not_future(value):
    """Lost/found dates can't be later than today (campus local date)."""
    if value > timezone.localdate():
        raise ValidationError("The date can't be in the future.")


def validate_photo_size(file):
    if file.size > MAX_PHOTO_BYTES:
        raise ValidationError("Photos must be 5 MB or smaller.")


class Tag(models.Model):
    """Fixed category set, created by a data migration."""

    name = models.CharField(max_length=40, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Item(models.Model):
    class Type(models.TextChoices):
        LOST = "LOST", "Lost"
        FOUND = "FOUND", "Found"

    class Location(models.TextChoices):
        LIBRARY = "LIBRARY", "Library"
        CAFETERIA = "CAFETERIA", "Cafeteria"
        STUDENT_CENTER = "STUDENT_CENTER", "Student Center"
        DORMS = "DORMS", "Dorms"
        GYM = "GYM", "Gym"
        CLASSROOM_BUILDING = "CLASSROOM_BUILDING", "Classroom Building"
        PARKING = "PARKING", "Parking"
        OTHER = "OTHER", "Other"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending review"
        OPEN = "OPEN", "Open"
        CLAIMED = "CLAIMED", "Claimed"
        RETURNED = "RETURNED", "Returned"

    type = models.CharField(max_length=5, choices=Type)
    title = models.CharField(max_length=100)
    description = models.TextField()
    location = models.CharField(max_length=20, choices=Location)
    date = models.DateField(
        "date lost/found",
        validators=[validate_not_future],
    )
    photo = models.ImageField(
        upload_to="items/",
        blank=True,
        validators=[validate_photo_size],
    )
    status = models.CharField(max_length=10, choices=Status, default=Status.PENDING)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="items",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    tags = models.ManyToManyField(Tag, blank=True, related_name="items")

    class Meta:
        ordering = ["-created_at", "-pk"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("items:detail", args=[self.pk])

    def _check_can_moderate(self, moderator, action):
        """Shared rules for approve/reject: a pending post, reviewed by a
        Faculty member or the Admin who isn't the poster."""
        if moderator.role not in (moderator.Role.FACULTY, moderator.Role.ADMIN):
            raise ValidationError(f"Only Faculty and the Admin can {action} posts.")
        if moderator == self.owner:
            raise ValidationError(
                f"You can't {action} your own post; another moderator must review it."
            )
        if self.status != self.Status.PENDING:
            raise ValidationError(f"Only posts waiting for review can be {action}d.")

    def approve(self, moderator):
        """Faculty/Admin approval: PENDING → OPEN, making the post public."""
        self._check_can_moderate(moderator, "approve")
        self.status = self.Status.OPEN
        self.save(update_fields=["status"])

    def reject(self, moderator, reason):
        """Faculty/Admin rejection: delete the post and tell the poster why."""
        self._check_can_moderate(moderator, "reject")
        reason = (reason or "").strip()
        if not reason:
            raise ValidationError("Please give a reason for rejecting this post.")
        with transaction.atomic():
            notice = RejectionNotice.objects.create(
                recipient=self.owner,
                item_title=self.title,
                reason=reason,
                rejected_by=moderator,
            )
            self.delete()
        return notice

    def is_visible_to(self, user):
        """Pending posts are seen only by their owner, Faculty and the Admin."""
        if self.status != self.Status.PENDING:
            return True
        if not user.is_authenticated:
            return False
        return user == self.owner or user.role in (
            user.Role.FACULTY,
            user.Role.ADMIN,
        )


class RejectionNotice(models.Model):
    """Tells a poster their post was rejected, and why. The item itself is gone."""

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="rejection_notices",
    )
    item_title = models.CharField(max_length=100)
    reason = models.TextField()
    rejected_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="rejections_made",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    dismissed = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at", "-pk"]

    def __str__(self):
        return f"Rejected: {self.item_title}"
