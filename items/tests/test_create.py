import datetime
import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from items import models
from items.models import Item, Tag


def post_data(**overrides):
    data = {
        "type": Item.Type.FOUND,
        "title": "Blue umbrella",
        "description": "Compact umbrella left by the front desk.",
        "location": Item.Location.LIBRARY,
        "date": (timezone.localdate() - datetime.timedelta(days=2)).isoformat(),
    }
    data.update(overrides)
    return data


@pytest.mark.django_db
def test_creating_a_post_makes_a_pending_item_owned_by_the_user(client, student):
    client.force_login(student)
    keys, bags = Tag.objects.get(name="Keys"), Tag.objects.get(name="Bags")

    response = client.post(reverse("items:create"), post_data(tags=[keys.pk, bags.pk]))

    assert Item.objects.count() == 1
    item = Item.objects.get()
    assert item.status == Item.Status.PENDING
    assert item.owner == student
    assert item.title == "Blue umbrella"
    assert set(item.tags.all()) == {keys, bags}
    assert response.status_code == 302
    assert response.url == reverse("items:detail", args=[item.pk])


@pytest.mark.django_db
def test_future_date_is_rejected_with_a_clear_message(client, student):
    client.force_login(student)
    tomorrow = timezone.localdate() + datetime.timedelta(days=1)

    response = client.post(reverse("items:create"), post_data(date=tomorrow))

    assert response.status_code == 200
    assert response.context["form"].errors["date"] == [
        "The date can't be in the future."
    ]
    assert not Item.objects.exists()

    # Today itself is fine.
    client.post(reverse("items:create"), post_data(date=timezone.localdate()))
    assert Item.objects.count() == 1


def image_file(name="photo.png", size=(10, 10)):
    """A small, real PNG built with Pillow."""
    buffer = io.BytesIO()
    Image.new("RGB", size, "blue").save(buffer, format="PNG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/png")


@pytest.mark.django_db
def test_impossible_date_is_rejected(client, student):
    client.force_login(student)

    response = client.post(reverse("items:create"), post_data(date="2025-02-30"))

    assert response.context["form"].errors["date"] == [
        "Enter a real date (YYYY-MM-DD)."
    ]
    assert not Item.objects.exists()


@pytest.mark.django_db
def test_photo_is_optional_and_a_real_image_is_saved(client, student):
    client.force_login(student)

    client.post(reverse("items:create"), post_data(photo=image_file()))
    client.post(reverse("items:create"), post_data(title="No photo"))

    with_photo, without_photo = Item.objects.order_by("pk")
    assert with_photo.photo.name.startswith("items/")
    assert not without_photo.photo


@pytest.mark.django_db
def test_non_image_photo_is_rejected(client, student):
    client.force_login(student)
    fake = SimpleUploadedFile("notes.png", b"not really an image")

    response = client.post(reverse("items:create"), post_data(photo=fake))

    assert "photo" in response.context["form"].errors
    assert "valid image" in response.context["form"].errors["photo"][0]
    assert not Item.objects.exists()


@pytest.mark.django_db
def test_photo_over_5_mb_is_rejected(client, student, monkeypatch):
    client.force_login(student)
    # Shrink the limit rather than building a real 5 MB file.
    monkeypatch.setattr(models, "MAX_PHOTO_BYTES", 10)

    response = client.post(reverse("items:create"), post_data(photo=image_file()))

    assert response.context["form"].errors["photo"] == [
        "Photos must be 5 MB or smaller."
    ]
    assert not Item.objects.exists()


@pytest.mark.django_db
def test_visitors_are_sent_to_log_in_to_post(client):
    url = reverse("items:create")

    response = client.post(url, post_data())

    assert response.status_code == 302
    assert response.url == f"{reverse('accounts:login')}?next={url}"
    assert not Item.objects.exists()


@pytest.mark.django_db
def test_date_picker_cannot_choose_future_days(client, student):
    client.force_login(student)

    response = client.get(reverse("items:create"))

    today = timezone.localdate().isoformat()
    assert 'type="date"' in response.content.decode()
    assert f'max="{today}"' in response.content.decode()
