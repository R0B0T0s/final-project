import pytest
from django.urls import reverse

from items.models import Item, Tag


@pytest.mark.django_db
def test_fixed_tags_exist_from_data_migration():
    assert set(Tag.objects.values_list("name", flat=True)) == {
        "Electronics",
        "Bags",
        "Keys",
        "Clothing",
        "Wallet",
        "Other",
    }


@pytest.mark.django_db
def test_my_posts_lists_only_my_posts_including_pending(
    client, student, other_student, make_item
):
    make_item(owner=student, title="My pending keys")
    make_item(owner=student, title="My open bag", status=Item.Status.OPEN)
    make_item(owner=other_student, title="Someone else's phone")
    client.force_login(student)

    response = client.get(reverse("items:my_posts"))

    content = response.content.decode()
    assert "My pending keys" in content
    assert "Pending review" in content
    assert "My open bag" in content
    assert "Someone else&#x27;s phone" not in content


@pytest.mark.django_db
def test_side_menu_post_an_item_links_to_create_page(client):
    response = client.get(reverse("items:list"))

    assert f'href="{reverse("items:create")}"' in response.content.decode()
