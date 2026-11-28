import re
from datetime import timedelta
from html import unescape
from urllib.parse import parse_qs, urlsplit

import pytest
from django.urls import reverse
from django.utils import timezone

from items.models import Item, Tag


@pytest.mark.django_db
def test_browse_shows_open_items_and_never_pending(client, student, make_item):
    make_item(owner=student, title="Open wallet", status=Item.Status.OPEN)
    make_item(owner=student, title="Pending phone")

    content = client.get(reverse("items:list")).content.decode()

    assert "Open wallet" in content
    assert "Pending phone" not in content


@pytest.mark.django_db
def test_search_matches_title_description_and_location_label(
    client, student, make_item
):
    make_item(
        owner=student,
        title="Blue umbrella",
        description="Left by the window.",
        location=Item.Location.LIBRARY,
        status=Item.Status.OPEN,
    )
    make_item(
        owner=student,
        title="Library card",
        description="Found near the gym.",
        location=Item.Location.GYM,
        status=Item.Status.OPEN,
    )
    make_item(
        owner=student,
        title="Water bottle",
        description="Has a LIBRARY sticker on it.",
        location=Item.Location.CAFETERIA,
        status=Item.Status.OPEN,
    )
    make_item(
        owner=student,
        title="Red scarf",
        description="Wool, knitted.",
        location=Item.Location.DORMS,
        status=Item.Status.OPEN,
    )

    content = client.get(reverse("items:list"), {"q": "library"}).content.decode()

    assert "Blue umbrella" in content  # location label match
    assert "Library card" in content  # title match
    assert "Water bottle" in content  # case-insensitive description match
    assert "Red scarf" not in content


@pytest.mark.django_db
def test_tag_filter_matches_any_selected_tag_without_duplicates(
    client, student, make_item
):
    wallet, keys, clothing = (
        Tag.objects.get(name=name) for name in ("Wallet", "Keys", "Clothing")
    )
    make_item(owner=student, title="Keyring wallet", status=Item.Status.OPEN).tags.set(
        [wallet, keys]
    )
    make_item(owner=student, title="Car keys", status=Item.Status.OPEN).tags.set([keys])
    make_item(owner=student, title="Grey hoodie", status=Item.Status.OPEN).tags.set(
        [clothing]
    )
    make_item(owner=student, title="Untagged thing", status=Item.Status.OPEN)

    content = client.get(
        reverse("items:list"), {"tag": ["Wallet", "Keys"]}
    ).content.decode()

    assert content.count("Keyring wallet") == 1  # two matching tags, listed once
    assert "Car keys" in content
    assert "Grey hoodie" not in content
    assert "Untagged thing" not in content


@pytest.mark.django_db
def test_pagination_links_keep_all_filters_and_change_only_the_page(
    client, student, make_item
):
    wallet, keys = Tag.objects.get(name="Wallet"), Tag.objects.get(name="Keys")
    for n in range(13):
        make_item(
            owner=student,
            title=f"Lost wallet {n:02}",
            type=Item.Type.LOST,
            status=Item.Status.OPEN,
        ).tags.set([wallet if n % 2 else keys])
    params = {
        "q": "wallet",
        "type": "LOST",
        "tag": ["Wallet", "Keys"],
        "location": "LIBRARY",
        "status": "OPEN",
        "sort": "title",
    }

    response = client.get(reverse("items:list"), params)

    hrefs = re.findall(r'class="page-link" href="([^"]+)"', response.content.decode())
    next_links = [unescape(h) for h in hrefs if "page=2" in h]
    assert next_links, "expected a link to page 2"
    query = parse_qs(urlsplit(next_links[0]).query)
    assert query == {
        "q": ["wallet"],
        "type": ["LOST"],
        "tag": ["Wallet", "Keys"],
        "location": ["LIBRARY"],
        "status": ["OPEN"],
        "sort": ["title"],
        "page": ["2"],
    }


def _titles(response):
    return [item.title for item in response.context["page_obj"]]


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (None, {"Open one"}),  # default is Open
        ("OPEN", {"Open one"}),
        ("CLAIMED", {"Claimed one"}),
        ("RETURNED", {"Returned one"}),
        ("ALL", {"Open one", "Claimed one", "Returned one"}),
        ("PENDING", {"Open one"}),  # not an option: falls back to Open
    ],
)
def test_status_filter_never_shows_pending(
    client, student, make_item, status, expected
):
    make_item(owner=student, title="Open one", status=Item.Status.OPEN)
    make_item(owner=student, title="Claimed one", status=Item.Status.CLAIMED)
    make_item(owner=student, title="Returned one", status=Item.Status.RETURNED)
    make_item(owner=student, title="Pending one")
    params = {"status": status} if status else {}

    response = client.get(reverse("items:list"), params)

    assert set(_titles(response)) == expected


@pytest.mark.django_db
def test_type_and_location_filters(client, student, make_item):
    open_ = Item.Status.OPEN
    make_item(
        owner=student, title="Lost gym", type="LOST", location="GYM", status=open_
    )
    make_item(
        owner=student, title="Found gym", type="FOUND", location="GYM", status=open_
    )
    make_item(
        owner=student, title="Lost dorm", type="LOST", location="DORMS", status=open_
    )
    url = reverse("items:list")

    assert set(_titles(client.get(url, {"type": "LOST"}))) == {"Lost gym", "Lost dorm"}
    assert set(_titles(client.get(url, {"location": "GYM"}))) == {
        "Lost gym",
        "Found gym",
    }
    assert _titles(client.get(url, {"type": "LOST", "location": "GYM"})) == ["Lost gym"]


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("sort", "expected"),
    [
        (None, ["Banana", "apple", "Cherry"]),  # default: recently posted
        ("newest", ["Banana", "apple", "Cherry"]),
        ("oldest", ["Cherry", "apple", "Banana"]),
        # Newest date first; apple and Banana share a date, newer post first.
        ("date", ["Cherry", "Banana", "apple"]),
        ("title", ["apple", "Banana", "Cherry"]),  # A–Z, ignoring case
        ("bogus", ["Banana", "apple", "Cherry"]),  # unknown: falls back to default
    ],
)
def test_sort_options(client, student, make_item, sort, expected):
    earlier = timezone.localdate() - timedelta(days=5)
    open_ = Item.Status.OPEN
    # Created in this order: Cherry (oldest post), apple, Banana (newest post),
    # but Cherry was lost/found most recently.
    make_item(owner=student, title="Cherry", date=timezone.localdate(), status=open_)
    make_item(owner=student, title="apple", date=earlier, status=open_)
    make_item(owner=student, title="Banana", date=earlier, status=open_)
    params = {"sort": sort} if sort else {}

    response = client.get(reverse("items:list"), params)

    assert _titles(response) == expected


@pytest.mark.django_db
def test_results_are_paginated_twelve_per_page(client, student, make_item):
    for n in range(13):
        make_item(owner=student, title=f"Item {n}", status=Item.Status.OPEN)
    url = reverse("items:list")

    assert len(_titles(client.get(url))) == 12
    assert len(_titles(client.get(url, {"page": 2}))) == 1
    assert len(_titles(client.get(url, {"page": "nonsense"}))) == 12


@pytest.mark.django_db
def test_htmx_request_returns_only_the_results_partial(client, student, make_item):
    make_item(owner=student, title="Open wallet", status=Item.Status.OPEN)
    url = reverse("items:list")

    full = client.get(url)
    partial = client.get(url, headers={"HX-Request": "true"})
    restore = client.get(
        url, headers={"HX-Request": "true", "HX-History-Restore-Request": "true"}
    )

    assert "<html" in full.content.decode()
    assert 'id="filters"' in full.content.decode()
    assert "Open wallet" in partial.content.decode()
    assert "<html" not in partial.content.decode()
    assert 'id="filters"' not in partial.content.decode()
    assert "<html" in restore.content.decode()  # Back after a cache miss: full page


@pytest.mark.django_db
def test_filter_panel_reflects_current_filters(client):
    content = client.get(
        reverse("items:list"), {"q": "keys", "tag": ["Keys"], "status": "ALL"}
    ).content.decode()

    assert 'value="keys"' in content
    assert re.search(r'<input[^>]*value="Keys"[^>]*checked', content)
    assert re.search(r'<option value="ALL" selected>', content)
