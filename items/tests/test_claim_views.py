import pytest
from django.urls import reverse

from items.models import Claim, Item

NOTE = "Initials R.B. on the strap. Text me at 555-0100."


@pytest.fixture
def open_item(student, make_item):
    return make_item(owner=student, status=Item.Status.OPEN, type=Item.Type.FOUND)


@pytest.fixture
def claimed_item(open_item, other_student):
    open_item.claim(other_student, NOTE)
    return open_item


def detail(client, item):
    return client.get(reverse("items:detail", args=[item.pk])).content.decode()


@pytest.mark.django_db
def test_claiming_through_the_form(client, other_student, open_item):
    client.force_login(other_student)
    url = reverse("items:claim", args=[open_item.pk])

    assert client.get(url).status_code == 405
    response = client.post(url, {"message": NOTE})

    assert response.url == open_item.get_absolute_url()
    claim = Claim.objects.get()
    assert claim.claimant == other_student
    assert claim.message == NOTE
    open_item.refresh_from_db()
    assert open_item.status == Item.Status.CLAIMED


@pytest.mark.django_db
def test_blank_note_is_refused_with_a_message(client, other_student, open_item):
    client.force_login(other_student)

    response = client.post(
        reverse("items:claim", args=[open_item.pk]), {"message": " "}, follow=True
    )

    assert not Claim.objects.exists()
    assert "Please add a note" in response.content.decode()


@pytest.mark.django_db
def test_anonymous_claim_redirects_to_login(client, open_item):
    url = reverse("items:claim", args=[open_item.pk])

    response = client.post(url, {"message": NOTE})

    assert response.status_code == 302
    assert response.url.startswith(reverse("accounts:login"))
    assert not Claim.objects.exists()
    # The detail page invites visitors to log in instead of showing the form.
    content = detail(client, open_item)
    assert "Log in</a> to say" in content
    assert 'name="message"' not in content


@pytest.mark.django_db
def test_pending_items_cannot_be_claimed_through_the_url(
    client, other_student, student, make_item
):
    pending = make_item(owner=student)
    client.force_login(other_student)

    response = client.post(reverse("items:claim", args=[pending.pk]), {"message": NOTE})

    assert response.status_code == 404
    assert not Claim.objects.exists()


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("item_type", "label", "other_label"),
    [
        (Item.Type.FOUND, "This is mine", "I found this"),
        (Item.Type.LOST, "I found this", "This is mine"),
    ],
)
def test_claim_button_wording_matches_type(
    client, student, other_student, make_item, item_type, label, other_label
):
    item = make_item(owner=student, status=Item.Status.OPEN, type=item_type)
    client.force_login(other_student)

    content = detail(client, item)

    assert label in content
    assert other_label not in content


@pytest.mark.django_db
def test_owner_sees_no_claim_form_on_own_post(client, student, open_item):
    client.force_login(student)

    assert 'name="message"' not in detail(client, open_item)


@pytest.mark.django_db
def test_claim_note_visible_only_to_poster_and_admin(
    client, student, faculty, admin, django_user_model, claimed_item
):
    for user in (student, admin):
        client.force_login(user)
        content = detail(client, claimed_item)
        assert NOTE in content
        assert "other_student" in content
        assert "Mark returned" in content

    # Visitors, another student and Faculty see only the Claimed badge.
    bystander = django_user_model.objects.create_user(username="bystander")
    for user in (None, bystander, faculty):
        client.logout()
        if user:
            client.force_login(user)
        content = detail(client, claimed_item)
        assert "Claimed" in content
        assert NOTE not in content
        assert "other_student" not in content
        assert "Mark returned" not in content


@pytest.mark.django_db
def test_claimant_sees_status_but_cannot_claim_again(
    client, other_student, claimed_item
):
    client.force_login(other_student)

    content = detail(client, claimed_item)

    assert "You claimed this item" in content
    assert 'name="message"' not in content


@pytest.mark.django_db
def test_owner_marks_returned_and_rejects_claims_via_post(
    client, student, other_student, make_item
):
    client.force_login(student)
    returned = make_item(owner=student, status=Item.Status.OPEN)
    returned.claim(other_student, NOTE)
    url = reverse("items:mark_returned", args=[returned.pk])
    assert client.get(url).status_code == 405

    response = client.post(url)

    assert response.url == returned.get_absolute_url()
    returned.refresh_from_db()
    assert returned.status == Item.Status.RETURNED

    reopened = make_item(owner=student, status=Item.Status.OPEN)
    reopened.claim(other_student, NOTE)
    client.post(reverse("items:reject_claim", args=[reopened.pk]))
    reopened.refresh_from_db()
    assert reopened.status == Item.Status.OPEN


@pytest.mark.django_db
def test_admin_settles_claims_via_post(client, admin, claimed_item):
    client.force_login(admin)

    client.post(reverse("items:mark_returned", args=[claimed_item.pk]))

    claimed_item.refresh_from_db()
    assert claimed_item.status == Item.Status.RETURNED


@pytest.mark.django_db
def test_other_users_cannot_settle_claims_via_post(
    client, other_student, faculty, claimed_item
):
    for user in (other_student, faculty):
        client.force_login(user)
        for name in ("mark_returned", "reject_claim"):
            response = client.post(
                reverse(f"items:{name}", args=[claimed_item.pk]), follow=True
            )
            assert "Only the poster or the Admin" in response.content.decode()

    claimed_item.refresh_from_db()
    assert claimed_item.status == Item.Status.CLAIMED
    assert claimed_item.active_claim is not None


@pytest.mark.django_db
def test_rejected_claimant_sees_notice_instead_of_form(
    client, student, other_student, claimed_item
):
    claimed_item.reject_claim(student)
    client.force_login(other_student)

    content = detail(client, claimed_item)

    assert "rejected your claim" in content
    assert 'name="message"' not in content


@pytest.mark.django_db
def test_my_claims_lists_claims_with_statuses(
    client, student, other_student, make_item
):
    active = make_item(owner=student, status=Item.Status.OPEN, title="Umbrella")
    active.claim(other_student, NOTE)
    rejected = make_item(owner=student, status=Item.Status.OPEN, title="Charger")
    rejected.claim(other_student, NOTE)
    rejected.reject_claim(student)
    accepted = make_item(owner=student, status=Item.Status.OPEN, title="Backpack")
    accepted.claim(other_student, NOTE)
    accepted.mark_returned(student)
    client.force_login(other_student)

    response = client.get(reverse("items:my_claims"))

    claims = {c.item.title: c.status for c in response.context["claims"]}
    assert claims == {
        "Umbrella": Claim.Status.ACTIVE,
        "Charger": Claim.Status.REJECTED,
        "Backpack": Claim.Status.ACCEPTED,
    }
    content = response.content.decode()
    for label in ("Active", "Rejected", "Accepted"):
        assert label in content


@pytest.mark.django_db
def test_my_claims_requires_login(client):
    response = client.get(reverse("items:my_claims"))

    assert response.url.startswith(reverse("accounts:login"))


@pytest.mark.django_db
def test_my_posts_lists_claims_needing_action(client, student, claimed_item):
    client.force_login(student)

    content = client.get(reverse("items:my_posts")).content.decode()

    assert "Claims waiting on you" in content
    assert "Claimed by other_student" in content


@pytest.mark.django_db
def test_badge_is_shown_in_the_side_menu(client, student, claimed_item):
    client.force_login(student)

    content = client.get(reverse("items:my_claims")).content.decode()

    assert 'title="Items needing your attention">1</span>' in content
