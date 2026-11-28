import pytest
from django.core.exceptions import ValidationError

from items.models import Claim, Item


@pytest.mark.django_db
def test_claim_creates_active_claim_and_refuses_owner_non_open_and_blank_note(
    student, other_student, make_item
):
    item = make_item(owner=student, status=Item.Status.OPEN)

    # The poster can't claim their own post.
    with pytest.raises(ValidationError):
        item.claim(student, "It's mine")
    # A note is required.
    with pytest.raises(ValidationError):
        item.claim(other_student, "   ")
    assert not Claim.objects.exists()

    claim = item.claim(other_student, "Has my ID inside. Text 555-0100.")

    item.refresh_from_db()
    assert item.status == Item.Status.CLAIMED
    assert claim.item == item
    assert claim.claimant == other_student
    assert claim.status == Claim.Status.ACTIVE
    assert claim.message == "Has my ID inside. Text 555-0100."

    # Once claimed (or pending/returned) the item can't be claimed again.
    pending = make_item(owner=student)
    for target in (item, pending):
        with pytest.raises(ValidationError):
            target.claim(other_student, "Mine too")
    assert Claim.objects.count() == 1


@pytest.mark.django_db
def test_rejecting_a_claim_reopens_item_and_blocks_that_claimant(
    student, other_student, faculty, make_item
):
    item = make_item(owner=student, status=Item.Status.OPEN)
    claim = item.claim(other_student, "It's mine, honest")

    item.reject_claim(student)

    item.refresh_from_db()
    claim.refresh_from_db()
    assert item.status == Item.Status.OPEN
    assert claim.status == Claim.Status.REJECTED

    # The rejected claimant can't lock the item up again...
    with pytest.raises(ValidationError):
        item.claim(other_student, "Really, it's mine")
    item.refresh_from_db()
    assert item.status == Item.Status.OPEN

    # ...but someone else still can, and the rejected claim is kept.
    item.claim(faculty, "Mine: initials R.B. inside")
    assert item.claims.filter(status=Claim.Status.ACTIVE).get().claimant == faculty
    assert item.claims.filter(status=Claim.Status.REJECTED).count() == 1


@pytest.mark.django_db
def test_mark_returned_accepts_claim_and_resolves_item(
    student, other_student, make_item
):
    item = make_item(owner=student, status=Item.Status.OPEN)
    claim = item.claim(other_student, "Mine")

    item.mark_returned(student)

    item.refresh_from_db()
    claim.refresh_from_db()
    assert item.status == Item.Status.RETURNED
    assert claim.status == Claim.Status.ACCEPTED
    # Nothing left to settle.
    with pytest.raises(ValidationError):
        item.mark_returned(student)
    with pytest.raises(ValidationError):
        item.reject_claim(student)


@pytest.mark.django_db
def test_admin_can_settle_claims_on_any_post(student, other_student, admin, make_item):
    returned = make_item(owner=student, status=Item.Status.OPEN)
    returned.claim(other_student, "Mine")
    returned.mark_returned(admin)
    returned.refresh_from_db()
    assert returned.status == Item.Status.RETURNED

    reopened = make_item(owner=student, status=Item.Status.OPEN)
    reopened.claim(other_student, "Mine")
    reopened.reject_claim(admin)
    reopened.refresh_from_db()
    assert reopened.status == Item.Status.OPEN


@pytest.mark.django_db
def test_others_cannot_settle_claims(student, other_student, faculty, make_item):
    item = make_item(owner=student, status=Item.Status.OPEN)
    claim = item.claim(other_student, "Mine")

    # Not the claimant, and not Faculty either: only the poster or the Admin.
    for user in (other_student, faculty):
        with pytest.raises(ValidationError):
            item.mark_returned(user)
        with pytest.raises(ValidationError):
            item.reject_claim(user)

    item.refresh_from_db()
    claim.refresh_from_db()
    assert item.status == Item.Status.CLAIMED
    assert claim.status == Claim.Status.ACTIVE


@pytest.mark.django_db
def test_settling_requires_an_active_claim(student, make_item):
    item = make_item(owner=student, status=Item.Status.OPEN)

    with pytest.raises(ValidationError):
        item.mark_returned(student)
    with pytest.raises(ValidationError):
        item.reject_claim(student)
    item.refresh_from_db()
    assert item.status == Item.Status.OPEN


@pytest.mark.django_db
def test_claims_are_deleted_with_their_item(student, other_student, make_item):
    item = make_item(owner=student, status=Item.Status.OPEN)
    item.claim(other_student, "Mine")

    item.delete()

    assert not Claim.objects.exists()
