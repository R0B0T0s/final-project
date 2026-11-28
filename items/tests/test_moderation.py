import pytest
from django.core.exceptions import ValidationError

from items.models import Item, RejectionNotice


@pytest.mark.django_db
def test_approve_opens_pending_post_and_refuses_non_pending(
    student, faculty, make_item
):
    item = make_item(owner=student)

    item.approve(faculty)

    item.refresh_from_db()
    assert item.status == Item.Status.OPEN

    # Approving again (or any non-pending post) is refused and changes nothing.
    with pytest.raises(ValidationError):
        item.approve(faculty)
    item.refresh_from_db()
    assert item.status == Item.Status.OPEN


@pytest.mark.django_db
def test_reject_requires_reason_deletes_item_and_notifies_poster(
    student, faculty, make_item
):
    item = make_item(owner=student, title="Junk post")

    # A blank reason is refused and nothing changes.
    with pytest.raises(ValidationError):
        item.reject(faculty, "   ")
    assert Item.objects.filter(pk=item.pk).exists()
    assert not RejectionNotice.objects.exists()

    item.reject(faculty, "Not a real item.")

    assert not Item.objects.filter(pk=item.pk).exists()
    notice = RejectionNotice.objects.get()
    assert notice.recipient == student
    assert notice.item_title == "Junk post"
    assert notice.reason == "Not a real item."
    assert notice.rejected_by == faculty
    assert notice.dismissed is False


@pytest.mark.django_db
def test_moderators_cannot_approve_or_reject_their_own_posts(faculty, admin, make_item):
    for moderator in (faculty, admin):
        item = make_item(owner=moderator)

        with pytest.raises(ValidationError):
            item.approve(moderator)
        with pytest.raises(ValidationError):
            item.reject(moderator, "Rejecting my own post.")

        # The post is still there, still waiting for someone else's review.
        item.refresh_from_db()
        assert item.status == Item.Status.PENDING
    assert not RejectionNotice.objects.exists()


@pytest.mark.django_db
def test_students_cannot_moderate_and_only_pending_posts_can_be_rejected(
    student, other_student, faculty, make_item
):
    item = make_item(owner=student)
    with pytest.raises(ValidationError):
        item.approve(other_student)
    with pytest.raises(ValidationError):
        item.reject(other_student, "Spam")

    open_item = make_item(owner=student, status=Item.Status.OPEN)
    with pytest.raises(ValidationError):
        open_item.reject(faculty, "Too late")
    assert Item.objects.filter(pk=open_item.pk).exists()
    assert not RejectionNotice.objects.exists()
