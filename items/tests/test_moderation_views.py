import pytest
from django.contrib.messages import get_messages
from django.urls import reverse

from items.models import Item, RejectionNotice


@pytest.mark.django_db
def test_review_queue_is_for_faculty_and_admin_only(
    client, student, faculty, admin, make_item
):
    make_item(owner=student, title="Waiting keys")
    make_item(owner=student, title="Public bag", status=Item.Status.OPEN)
    url = reverse("items:review_queue")

    response = client.get(url)
    assert response.status_code == 302
    assert response.url.startswith(reverse("accounts:login"))

    client.force_login(student)
    assert client.get(url).status_code == 403

    for moderator in (faculty, admin):
        client.force_login(moderator)
        response = client.get(url)
        assert response.status_code == 200
        content = response.content.decode()
        assert "Waiting keys" in content
        assert "Public bag" not in content


@pytest.mark.django_db
def test_students_and_visitors_cannot_approve_or_reject(
    client, student, other_student, make_item
):
    item = make_item(owner=student)
    approve = reverse("items:approve", args=[item.pk])
    reject = reverse("items:reject", args=[item.pk])

    assert client.post(approve).status_code == 302  # to login
    client.force_login(other_student)
    assert client.post(approve).status_code == 403
    assert client.post(reject, {"reason": "Spam"}).status_code == 403

    item.refresh_from_db()
    assert item.status == Item.Status.PENDING
    assert not RejectionNotice.objects.exists()


@pytest.mark.django_db
def test_approve_and_reject_are_post_only(client, faculty, student, make_item):
    item = make_item(owner=student)
    client.force_login(faculty)

    assert client.get(reverse("items:approve", args=[item.pk])).status_code == 405
    assert client.get(reverse("items:reject", args=[item.pk])).status_code == 405


@pytest.mark.django_db
def test_faculty_approves_through_view_and_item_becomes_public(
    client, faculty, student, make_item
):
    item = make_item(owner=student, title="Blue umbrella")
    client.force_login(faculty)

    response = client.post(reverse("items:approve", args=[item.pk]))

    assert response.url == reverse("items:review_queue")
    item.refresh_from_db()
    assert item.status == Item.Status.OPEN

    client.logout()
    assert b"Blue umbrella" in client.get(reverse("items:list")).content
    assert client.get(item.get_absolute_url()).status_code == 200


@pytest.mark.django_db
def test_approve_from_detail_page_returns_there_and_ignores_offsite_next(
    client, faculty, student, make_item
):
    item = make_item(owner=student)
    other = make_item(owner=student)
    client.force_login(faculty)

    response = client.post(
        reverse("items:approve", args=[item.pk]), {"next": item.get_absolute_url()}
    )
    assert response.url == item.get_absolute_url()

    response = client.post(
        reverse("items:approve", args=[other.pk]), {"next": "https://evil.example/"}
    )
    assert response.url == reverse("items:review_queue")


@pytest.mark.django_db
def test_reject_through_view_needs_reason_then_deletes_and_notifies(
    client, faculty, student, make_item
):
    item = make_item(owner=student, title="Junk post")
    client.force_login(faculty)
    url = reverse("items:reject", args=[item.pk])

    response = client.post(url, {"reason": ""})
    assert response.url == reverse("items:review_queue")
    assert Item.objects.filter(pk=item.pk).exists()
    assert "reason" in str(list(get_messages(response.wsgi_request))[0])

    client.post(url, {"reason": "Not a real item."})
    assert not Item.objects.filter(pk=item.pk).exists()
    assert RejectionNotice.objects.get().recipient == student


@pytest.mark.django_db
def test_moderator_cannot_approve_own_post_through_view(client, faculty, make_item):
    item = make_item(owner=faculty)
    client.force_login(faculty)

    response = client.post(reverse("items:approve", args=[item.pk]), follow=True)

    item.refresh_from_db()
    assert item.status == Item.Status.PENDING
    assert "your own post" in response.content.decode()


@pytest.mark.django_db
def test_detail_shows_moderation_controls_only_to_other_moderators(
    client, other_student, faculty, admin, make_item
):
    item = make_item(owner=faculty)
    approve_url = reverse("items:approve", args=[item.pk])

    for viewer, sees_controls in (
        (faculty, False),  # the owner
        (admin, True),
        (other_student, False),  # can't even see it: 404
    ):
        client.force_login(viewer)
        response = client.get(item.get_absolute_url())
        assert (approve_url in response.content.decode()) is sees_controls

    # Once approved, nobody sees the controls.
    item.approve(admin)
    client.force_login(admin)
    assert approve_url not in client.get(item.get_absolute_url()).content.decode()


@pytest.mark.django_db
def test_review_queue_hides_buttons_on_moderators_own_posts(
    client, faculty, student, make_item
):
    own = make_item(owner=faculty, title="My own")
    theirs = make_item(owner=student, title="Theirs")
    client.force_login(faculty)

    content = client.get(reverse("items:review_queue")).content.decode()

    assert reverse("items:approve", args=[own.pk]) not in content
    assert reverse("items:approve", args=[theirs.pk]) in content
    assert "Another moderator must review it" in content


@pytest.mark.django_db
def test_review_queue_menu_link_only_for_faculty_and_admin(
    client, student, faculty, admin
):
    queue = f'href="{reverse("items:review_queue")}"'

    assert queue not in client.get(reverse("items:list")).content.decode()
    client.force_login(student)
    assert queue not in client.get(reverse("items:list")).content.decode()
    for moderator in (faculty, admin):
        client.force_login(moderator)
        assert queue in client.get(reverse("items:list")).content.decode()
