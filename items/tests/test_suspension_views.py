import datetime

import pytest
from django.urls import reverse
from django.utils import timezone

from accounts.models import AccountReport
from items.models import Claim, Item


@pytest.mark.django_db
def test_suspended_user_cannot_create_a_post_through_the_create_page(
    client, suspended_student
):
    """Required: a suspended account submitting the real create form is
    refused, and no item is created."""
    client.force_login(suspended_student)
    data = {
        "type": Item.Type.FOUND,
        "title": "Blue umbrella",
        "description": "Compact umbrella left by the front desk.",
        "location": Item.Location.LIBRARY,
        "date": (timezone.localdate() - datetime.timedelta(days=1)).isoformat(),
    }

    response = client.post(reverse("items:create"), data, follow=True)

    assert not Item.objects.exists()
    assert "Your account is suspended" in response.content.decode()


@pytest.fixture
def suspended_faculty(faculty):
    faculty.suspended_until = timezone.now() + datetime.timedelta(days=1)
    faculty.save()
    return faculty


@pytest.mark.django_db
def test_suspended_user_cannot_edit_their_post(client, suspended_student, make_item):
    item = make_item(owner=suspended_student, status=Item.Status.OPEN)
    client.force_login(suspended_student)
    url = reverse("items:edit", args=[item.pk])

    assert client.get(url).status_code == 302
    client.post(url, {"title": "Changed", "type": item.type})

    item.refresh_from_db()
    assert item.title == "Black wallet"
    assert item.status == Item.Status.OPEN


@pytest.mark.django_db
def test_suspended_user_cannot_claim(client, suspended_student, student, make_item):
    item = make_item(owner=student, status=Item.Status.OPEN)
    client.force_login(suspended_student)

    client.post(reverse("items:claim", args=[item.pk]), {"message": "Mine!"})

    assert not Claim.objects.exists()
    item.refresh_from_db()
    assert item.status == Item.Status.OPEN


@pytest.mark.django_db
def test_suspended_user_cannot_report(client, suspended_student, student):
    client.force_login(suspended_student)
    url = reverse("accounts:report", args=[student.pk])

    client.post(url, {"reason": "Spam"})

    assert not AccountReport.objects.exists()


@pytest.mark.django_db
def test_suspended_faculty_cannot_approve_or_reject(
    client, suspended_faculty, student, make_item
):
    to_approve = make_item(owner=student)
    to_reject = make_item(owner=student)
    client.force_login(suspended_faculty)

    client.post(reverse("items:approve", args=[to_approve.pk]))
    client.post(reverse("items:reject", args=[to_reject.pk]), {"reason": "Junk"})

    to_approve.refresh_from_db()
    to_reject.refresh_from_db()
    assert to_approve.status == Item.Status.PENDING
    assert to_reject.status == Item.Status.PENDING


@pytest.mark.django_db
def test_suspended_user_can_still_log_in_browse_and_see_own_posts(
    client, suspended_student, make_item
):
    item = make_item(owner=suspended_student)

    assert client.login(username="suspended_student", password="x")
    assert client.get(reverse("items:list")).status_code == 200
    assert client.get(reverse("items:my_posts")).status_code == 200
    page = client.get(item.get_absolute_url()).content.decode()
    assert "Your account is suspended" in page
    assert reverse("items:edit", args=[item.pk]) not in page


@pytest.mark.django_db
def test_suspended_user_can_delete_their_post(client, suspended_student, make_item):
    item = make_item(owner=suspended_student, status=Item.Status.OPEN)
    client.force_login(suspended_student)

    client.post(reverse("items:delete", args=[item.pk]))

    assert not Item.objects.exists()


@pytest.mark.django_db
def test_suspended_user_can_settle_claims_on_their_posts(
    client, suspended_student, student, make_item
):
    returned = make_item(owner=suspended_student, status=Item.Status.OPEN)
    reopened = make_item(owner=suspended_student, status=Item.Status.OPEN)
    returned.claim(student, "Mine, blue strap.")
    reopened.claim(student, "Mine too.")
    client.force_login(suspended_student)

    client.post(reverse("items:mark_returned", args=[returned.pk]))
    client.post(reverse("items:reject_claim", args=[reopened.pk]))

    returned.refresh_from_db()
    reopened.refresh_from_db()
    assert returned.status == Item.Status.RETURNED
    assert reopened.status == Item.Status.OPEN


@pytest.mark.django_db
def test_report_link_on_detail_for_non_owners_only(
    client, student, other_student, suspended_student, make_item
):
    item = make_item(owner=student, status=Item.Status.OPEN)
    report = reverse("accounts:report", args=[student.pk])

    assert report in client.get(item.get_absolute_url()).content.decode()
    client.force_login(other_student)
    assert report in client.get(item.get_absolute_url()).content.decode()
    client.force_login(student)
    assert report not in client.get(item.get_absolute_url()).content.decode()
    client.force_login(suspended_student)
    assert report not in client.get(item.get_absolute_url()).content.decode()
