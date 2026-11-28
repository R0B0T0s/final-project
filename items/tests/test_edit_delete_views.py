import datetime

import pytest
from django.urls import reverse
from django.utils import timezone

from items.models import Item


@pytest.mark.django_db
def test_editing_an_open_post_sends_it_back_to_review_and_off_browse(
    client, student, make_item
):
    item = make_item(owner=student, status=Item.Status.OPEN, title="Black wallet")
    assert "Black wallet" in client.get(reverse("items:list")).content.decode()
    client.force_login(student)

    response = client.post(
        reverse("items:edit", args=[item.pk]),
        {
            "type": Item.Type.FOUND,
            "title": "Brown leather wallet",
            "description": "Leather wallet with a campus ID inside.",
            "location": Item.Location.LIBRARY,
            "date": (timezone.localdate() - datetime.timedelta(days=1)).isoformat(),
        },
    )

    assert response.status_code == 302
    assert response.url == reverse("items:detail", args=[item.pk])
    item.refresh_from_db()
    assert item.title == "Brown leather wallet"
    assert item.status == Item.Status.PENDING
    client.logout()
    content = client.get(reverse("items:list")).content.decode()
    assert "Brown leather wallet" not in content
    assert "Black wallet" not in content


def edit(item):
    return reverse("items:edit", args=[item.pk])


def delete(item):
    return reverse("items:delete", args=[item.pk])


def _detail(client, item):
    return client.get(reverse("items:detail", args=[item.pk])).content.decode()


@pytest.mark.django_db
def test_edit_and_delete_need_login_and_delete_is_post_only(client, student, make_item):
    item = make_item(owner=student, status=Item.Status.OPEN)
    for name in ("items:edit", "items:delete"):
        url = reverse(name, args=[item.pk])
        response = client.post(url)
        assert response.status_code == 302
        assert response.url.startswith(reverse("accounts:login"))

    client.force_login(student)
    assert client.get(reverse("items:delete", args=[item.pk])).status_code == 405
    assert Item.objects.filter(pk=item.pk).exists()


@pytest.mark.django_db
def test_edit_page_refuses_non_owner_and_locked_posts(
    client, student, other_student, make_item
):
    open_item = make_item(owner=student, status=Item.Status.OPEN)
    claimed = make_item(owner=student, status=Item.Status.CLAIMED)

    client.force_login(other_student)
    response = client.post(
        reverse("items:edit", args=[open_item.pk]), {"title": "Hijacked"}
    )
    assert response.url == open_item.get_absolute_url()
    open_item.refresh_from_db()
    assert open_item.title == "Black wallet"
    # Someone else's pending post stays hidden.
    pending = make_item(owner=student)
    assert client.get(reverse("items:edit", args=[pending.pk])).status_code == 404

    client.force_login(student)
    assert client.get(reverse("items:edit", args=[open_item.pk])).status_code == 200
    response = client.get(reverse("items:edit", args=[claimed.pk]))
    assert response.url == claimed.get_absolute_url()


@pytest.mark.django_db
def test_delete_view_refuses_owner_while_claimed_and_deletes_otherwise(
    client, student, other_student, admin, make_item
):
    item = make_item(owner=student, status=Item.Status.OPEN)
    item.claim(other_student, "Mine: has my ID inside.")
    client.force_login(student)

    client.post(reverse("items:delete", args=[item.pk]))
    assert Item.objects.filter(pk=item.pk).exists()

    item.reject_claim(student)
    response = client.post(reverse("items:delete", args=[item.pk]))
    assert response.url == reverse("items:my_posts")
    assert not Item.objects.filter(pk=item.pk).exists()

    claimed = make_item(owner=student, status=Item.Status.OPEN)
    claimed.claim(other_student, "Mine again.")
    client.force_login(admin)
    client.post(reverse("items:delete", args=[claimed.pk]))
    assert not Item.objects.filter(pk=claimed.pk).exists()


@pytest.mark.django_db
def test_owner_panel_shows_edit_and_delete_only_when_allowed(
    client, student, other_student, make_item
):
    open_item = make_item(owner=student, status=Item.Status.OPEN)
    claimed = make_item(owner=student, status=Item.Status.OPEN)
    claimed.claim(other_student, "Mine.")
    returned = make_item(owner=student, status=Item.Status.RETURNED)

    client.force_login(student)
    page = _detail(client, open_item)
    assert edit(open_item) in page and delete(open_item) in page
    page = _detail(client, claimed)
    assert edit(claimed) not in page and delete(claimed) not in page
    page = _detail(client, returned)
    assert edit(returned) not in page and delete(returned) in page

    client.force_login(other_student)
    page = _detail(client, open_item)
    assert edit(open_item) not in page and delete(open_item) not in page
