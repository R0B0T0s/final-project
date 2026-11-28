import datetime

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from accounts.models import AccountReport


@pytest.mark.django_db
def test_suspending_from_a_report_sets_the_outcome_and_end_time(
    admin, student, other_student
):
    report = AccountReport.objects.create(
        reporter=other_student, reported=student, reason="Fake posts"
    )

    report.suspend(admin, AccountReport.Duration.SEVEN_DAYS)

    report.refresh_from_db()
    student.refresh_from_db()
    assert report.status == AccountReport.Status.SUSPENDED
    assert report.duration == AccountReport.Duration.SEVEN_DAYS
    assert report.reviewed_by == admin
    expected = timezone.now() + datetime.timedelta(days=7)
    assert abs(student.suspended_until - expected) < datetime.timedelta(minutes=1)
    assert student.is_suspended


@pytest.mark.django_db
def test_a_shorter_new_suspension_never_shortens_an_existing_one(
    admin, student, other_student
):
    existing_end = timezone.now() + datetime.timedelta(days=30)
    student.suspended_until = existing_end
    student.save()
    report = AccountReport.objects.create(
        reporter=other_student, reported=student, reason="Spam again"
    )

    report.suspend(admin, AccountReport.Duration.ONE_DAY)

    student.refresh_from_db()
    assert student.suspended_until == existing_end


@pytest.mark.django_db
def test_filing_requires_a_reason_and_refuses_self_reports(student, other_student):
    with pytest.raises(ValidationError, match="reason|why"):
        AccountReport.file(other_student, student, "   ")
    with pytest.raises(ValidationError, match="your own account"):
        AccountReport.file(student, student, "Testing")
    assert not AccountReport.objects.exists()


@pytest.mark.django_db
def test_duplicate_reports_are_kept_as_separate_records(student, other_student):
    AccountReport.file(other_student, student, "Spam")
    AccountReport.file(other_student, student, "Spam again")

    assert AccountReport.objects.filter(reported=student).count() == 2


@pytest.mark.django_db
def test_dismiss_records_the_outcome_and_leaves_the_user_alone(
    admin, student, other_student
):
    report = AccountReport.file(other_student, student, "Rude")

    report.dismiss(admin)

    report.refresh_from_db()
    student.refresh_from_db()
    assert report.status == AccountReport.Status.DISMISSED
    assert report.reviewed_by == admin
    assert report.reviewed_at is not None
    assert student.suspended_until is None


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("duration", "days"),
    [
        (AccountReport.Duration.ONE_DAY, 1),
        (AccountReport.Duration.THIRTY_DAYS, 30),
        (AccountReport.Duration.PERMANENT, 365 * 100),
    ],
)
def test_each_duration_sets_the_matching_end_time(
    admin, student, other_student, duration, days
):
    AccountReport.file(other_student, student, "Spam").suspend(admin, duration)

    student.refresh_from_db()
    expected = timezone.now() + datetime.timedelta(days=days)
    assert abs(student.suspended_until - expected) < datetime.timedelta(minutes=1)
    assert student.is_permanently_suspended == (
        duration == AccountReport.Duration.PERMANENT
    )


@pytest.mark.django_db
def test_a_longer_new_suspension_extends_the_existing_one(
    admin, student, other_student
):
    student.suspended_until = timezone.now() + datetime.timedelta(days=1)
    student.save()

    AccountReport.file(other_student, student, "Spam").suspend(
        admin, AccountReport.Duration.THIRTY_DAYS
    )

    student.refresh_from_db()
    assert student.suspended_until > timezone.now() + datetime.timedelta(days=29)


@pytest.mark.django_db
def test_admin_cannot_suspend_themselves(admin, student):
    report = AccountReport.file(student, admin, "Too strict")

    with pytest.raises(ValidationError, match="your own account"):
        report.suspend(admin, AccountReport.Duration.ONE_DAY)

    admin.refresh_from_db()
    report.refresh_from_db()
    assert admin.suspended_until is None
    assert report.status == AccountReport.Status.PENDING


@pytest.mark.django_db
def test_only_admin_reviews_and_only_pending_reports(
    admin, faculty, student, other_student
):
    report = AccountReport.file(other_student, student, "Spam")
    with pytest.raises(ValidationError, match="Only the Admin"):
        report.suspend(faculty, AccountReport.Duration.ONE_DAY)
    with pytest.raises(ValidationError, match="Only the Admin"):
        report.dismiss(faculty)

    report.dismiss(admin)
    with pytest.raises(ValidationError, match="already been reviewed"):
        report.suspend(admin, AccountReport.Duration.ONE_DAY)


@pytest.mark.django_db
def test_unknown_duration_is_refused(admin, student, other_student):
    report = AccountReport.file(other_student, student, "Spam")

    with pytest.raises(ValidationError, match="how long"):
        report.suspend(admin, "FOREVER-ISH")


@pytest.mark.django_db
def test_a_suspension_that_has_ended_no_longer_counts(student):
    student.suspended_until = timezone.now() - datetime.timedelta(seconds=1)

    assert not student.is_suspended
