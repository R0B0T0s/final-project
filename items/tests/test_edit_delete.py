import pytest
from django.core.exceptions import ValidationError

from items.models import Claim, Item, Tag


@pytest.mark.django_db
def test_edit_is_owner_only_while_pending_or_open_and_sends_open_back_to_review(
    student, other_student, make_item
):
    pending = make_item(owner=student)
    pending.edit(student, title="Brown wallet")
    pending.refresh_from_db()
    assert pending.title == "Brown wallet"
    assert pending.status == Item.Status.PENDING

    # Editing an approved post sends it back for re-review.
    open_item = make_item(owner=student, status=Item.Status.OPEN)
    wallet = Tag.objects.get(name="Wallet")
    open_item.edit(student, description="Has a red stripe.", tags=[wallet])
    open_item.refresh_from_db()
    assert open_item.description == "Has a red stripe."
    assert list(open_item.tags.all()) == [wallet]
    assert open_item.status == Item.Status.PENDING

    # Only the owner can edit.
    someone_elses = make_item(owner=student, status=Item.Status.OPEN)
    with pytest.raises(ValidationError):
        someone_elses.edit(other_student, title="Hijacked")
    someone_elses.refresh_from_db()
    assert someone_elses.title == "Black wallet"
    assert someone_elses.status == Item.Status.OPEN

    # Claimed and returned posts are locked.
    for status in (Item.Status.CLAIMED, Item.Status.RETURNED):
        locked = make_item(owner=student, status=status)
        with pytest.raises(ValidationError):
            locked.edit(student, title="Changed")
        locked.refresh_from_db()
        assert locked.title == "Black wallet"
        assert locked.status == status


@pytest.mark.django_db
def test_delete_refuses_owner_while_claimed_and_admin_can_always_delete(
    student, other_student, admin, make_item
):
    # The owner can't make an active claim vanish by deleting the post.
    claimed = make_item(owner=student, status=Item.Status.OPEN)
    claim = claimed.claim(other_student, "Mine: has my ID inside.")
    with pytest.raises(ValidationError):
        claimed.delete_by(student)
    assert Item.objects.filter(pk=claimed.pk).exists()

    # Nobody but the owner or the Admin can delete.
    with pytest.raises(ValidationError):
        claimed.delete_by(other_student)
    assert Item.objects.filter(pk=claimed.pk).exists()

    # The owner can delete in any other state.
    for status in (Item.Status.PENDING, Item.Status.OPEN, Item.Status.RETURNED):
        item = make_item(owner=student, status=status)
        item.delete_by(student)
        assert not Item.objects.filter(pk=item.pk).exists()

    # The Admin can always delete, even while claimed; claims go with the item.
    claimed.delete_by(admin)
    assert not Item.objects.filter(pk=claimed.pk).exists()
    assert not Claim.objects.filter(pk=claim.pk).exists()
