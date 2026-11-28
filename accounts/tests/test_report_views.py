import pytest
from django.urls import reverse

from accounts.models import AccountReport


def report_url(user):
    return reverse("accounts:report", args=[user.pk])


@pytest.mark.django_db
def test_reporting_an_account_through_the_form(client, student, other_student):
    client.force_login(other_student)
    item_path = "/items/1/"

    assert client.get(report_url(student)).status_code == 200
    response = client.post(
        report_url(student), {"reason": "Posting fake items", "next": item_path}
    )

    assert response.status_code == 302
    assert response.url == item_path
    report = AccountReport.objects.get()
    assert report.reporter == other_student
    assert report.reported == student
    assert report.status == AccountReport.Status.PENDING


@pytest.mark.django_db
def test_report_requires_a_reason(client, student, other_student):
    client.force_login(other_student)

    response = client.post(report_url(student), {"reason": ""})

    assert response.status_code == 200
    assert not AccountReport.objects.exists()


@pytest.mark.django_db
def test_cannot_report_yourself_through_the_view(client, student):
    client.force_login(student)

    response = client.post(report_url(student), {"reason": "Me"}, follow=True)

    assert not AccountReport.objects.exists()
    assert "can&#x27;t report your own account" in response.content.decode()


@pytest.mark.django_db
def test_anonymous_report_redirects_to_login(client, student):
    response = client.post(report_url(student), {"reason": "Spam"})

    assert response.status_code == 302
    assert response.url.startswith(reverse("accounts:login"))
    assert not AccountReport.objects.exists()


@pytest.mark.django_db
def test_only_admin_can_view_and_review_reports(
    client, admin, faculty, student, other_student
):
    report = AccountReport.file(other_student, student, "Spam")
    review = reverse("accounts:review_report", args=[report.pk])
    data = {"action": "suspend", "duration": AccountReport.Duration.ONE_DAY}

    response = client.get(reverse("accounts:reports"))
    assert response.url.startswith(reverse("accounts:login"))
    for user in (student, faculty):
        client.force_login(user)
        assert client.get(reverse("accounts:reports")).status_code == 403
        assert client.post(review, data).status_code == 403
    report.refresh_from_db()
    assert report.status == AccountReport.Status.PENDING

    client.force_login(admin)
    page = client.get(reverse("accounts:reports"))
    assert page.status_code == 200
    assert "Spam" in page.content.decode()
    assert client.get(review).status_code == 405


@pytest.mark.django_db
def test_admin_suspends_and_dismisses_through_the_reports_page(
    client, admin, student, other_student
):
    suspend_me = AccountReport.file(other_student, student, "Spam")
    dismiss_me = AccountReport.file(student, other_student, "Rude")
    client.force_login(admin)

    client.post(
        reverse("accounts:review_report", args=[suspend_me.pk]),
        {"action": "suspend", "duration": AccountReport.Duration.SEVEN_DAYS},
    )
    client.post(
        reverse("accounts:review_report", args=[dismiss_me.pk]), {"action": "dismiss"}
    )

    student.refresh_from_db()
    other_student.refresh_from_db()
    assert student.is_suspended
    assert not other_student.is_suspended
    suspend_me.refresh_from_db()
    dismiss_me.refresh_from_db()
    assert suspend_me.status == AccountReport.Status.SUSPENDED
    assert dismiss_me.status == AccountReport.Status.DISMISSED


@pytest.mark.django_db
def test_reports_link_shown_only_to_admin(client, admin, faculty):
    reports = reverse("accounts:reports")
    client.force_login(faculty)
    assert reports not in client.get("/").content.decode()
    client.force_login(admin)
    assert reports in client.get("/").content.decode()
