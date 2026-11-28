import pytest
from django.urls import reverse

from items.models import Item


@pytest.mark.django_db
def test_browse_shows_open_items_and_never_pending(client, student, make_item):
    make_item(owner=student, title="Open wallet", status=Item.Status.OPEN)
    make_item(owner=student, title="Pending phone")

    content = client.get(reverse("items:list")).content.decode()

    assert "Open wallet" in content
    assert "Pending phone" not in content
