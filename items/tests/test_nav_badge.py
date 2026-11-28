import pytest
from django.urls import reverse

from items.models import Item


@pytest.mark.django_db
def test_badge_counts_items_with_active_claim_plus_undismissed_notices(
    client, student, other_student, faculty, make_item
):
    # Two of the student's items have an active claim.
    for title in ("Wallet", "Keys"):
        make_item(owner=student, status=Item.Status.OPEN, title=title).claim(
            other_student, "Mine"
        )
    # Not counted: an open item, a rejected claim, a returned item.
    make_item(owner=student, status=Item.Status.OPEN)
    reopened = make_item(owner=student, status=Item.Status.OPEN)
    reopened.claim(other_student, "Mine")
    reopened.reject_claim(student)
    make_item(owner=student, status=Item.Status.RETURNED)
    # One undismissed rejection notice counts; a dismissed one doesn't.
    make_item(owner=student, title="Junk").reject(faculty, "Spam")
    dismissed = make_item(owner=student, title="Old").reject(faculty, "Blurry")
    dismissed.dismissed = True
    dismissed.save()
    # Another user's claimed item doesn't count toward the student's badge.
    make_item(owner=other_student, status=Item.Status.OPEN).claim(student, "Mine")

    client.force_login(student)
    response = client.get(reverse("items:list"))

    assert response.context["my_posts_badge"] == 3
    assert "My posts" in response.content.decode()


@pytest.mark.django_db
def test_no_badge_for_visitors(client):
    response = client.get(reverse("items:list"))

    assert response.context["my_posts_badge"] == 0
