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

    def claim(self, user, message):
        """Any logged-in non-owner claims an OPEN item with a private note."""
        if user == self.owner:
            raise ValidationError("You can't claim your own post.")
        if self.status != self.Status.OPEN:
            raise ValidationError("Only open items can be claimed.")
        if self.claims.filter(claimant=user, status=Claim.Status.REJECTED).exists():
            raise ValidationError(
                "The poster already rejected your claim on this item, "
                "so you can't claim it again."
            )
        message = (message or "").strip()
        if not message:
            raise ValidationError(
                "Please add a note with identifying details and how to reach you."
            )
        with transaction.atomic():
            claim = Claim.objects.create(item=self, claimant=user, message=message)
            self.status = self.Status.CLAIMED
            self.save(update_fields=["status"])
        return claim

    def reject_claim(self, user):
        """Owner or Admin rejects the active claim: claim REJECTED, item OPEN."""
        claim = self._active_claim_for(user, "reject the claim on")
        with transaction.atomic():
            claim.status = Claim.Status.REJECTED
            claim.save(update_fields=["status"])
            self.status = self.Status.OPEN
            self.save(update_fields=["status"])
        return claim

    def mark_returned(self, user):
        """Owner or Admin confirms the handoff: claim ACCEPTED, item RETURNED."""
        claim = self._active_claim_for(user, "mark returned")
        with transaction.atomic():
            claim.status = Claim.Status.ACCEPTED
            claim.save(update_fields=["status"])
            self.status = self.Status.RETURNED
            self.save(update_fields=["status"])
        return claim

    def edit(self, user, **changes):
        """Owner edits a PENDING or OPEN post; an OPEN post goes back to review.

        `changes` maps field names (e.g. a form's cleaned_data) to new values.
        """
        self.check_can_edit(user)
        tags = changes.pop("tags", None)
        with transaction.atomic():
            for name, value in changes.items():
                # save_form_data handles file fields (a cleared photo is False).
                self._meta.get_field(name).save_form_data(self, value)
            self.status = self.Status.PENDING
            self.save()
            if tags is not None:
                self.tags.set(tags)

    def check_can_edit(self, user):
        if user != self.owner:
            raise ValidationError("Only the poster can edit this post.")
        if not self.can_be_edited:
            raise ValidationError(
                "This post can't be edited once it has been claimed or returned."
            )

    def delete_by(self, user):
        """Owner deletes their post (not while CLAIMED); the Admin always can.
        Claims are deleted with the item (cascade)."""
        self.check_can_delete(user)
        self.delete()

    def check_can_delete(self, user):
        if user.role == user.Role.ADMIN:
            return
        if user != self.owner:
            raise ValidationError("Only the poster or the Admin can delete this post.")
        if self.status == self.Status.CLAIMED:
            raise ValidationError(
                "This item has an active claim. Mark it returned or reject the "
                "claim before deleting it."
            )

    @property
    def can_be_edited(self):
        return self.status in (self.Status.PENDING, self.Status.OPEN)

    @property
    def claim_button_label(self):
        """Wording that fits the post: owners claim Found items, finders Lost ones."""
        return "This is mine" if self.type == self.Type.FOUND else "I found this"

    def _active_claim_for(self, user, action):
        """Shared rules for settling a claim: the poster or the Admin, acting on
        a CLAIMED item. Returns the item's active claim."""
        if user != self.owner and user.role != user.Role.ADMIN:
            raise ValidationError(f"Only the poster or the Admin can {action} this.")
        claim = self.active_claim
        if self.status != self.Status.CLAIMED or claim is None:
            raise ValidationError("This item doesn't have an active claim.")
        return claim

    @property
    def active_claim(self):
        return self.claims.filter(status=Claim.Status.ACTIVE).first()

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


class Claim(models.Model):
    """Someone saying "this is mine" (Found post) or "I found this" (Lost post).

    The message is private: only the poster and the Admin see it.
    """

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        REJECTED = "REJECTED", "Rejected"
        ACCEPTED = "ACCEPTED", "Accepted"

    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name="claims")
    claimant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="claims",
    )
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=10, choices=Status, default=Status.ACTIVE)

    class Meta:
        ordering = ["-created_at", "-pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["item"],
                condition=models.Q(status="ACTIVE"),
                name="one_active_claim_per_item",
            )
        ]

    def __str__(self):
        return f"Claim on {self.item} by {self.claimant}"
