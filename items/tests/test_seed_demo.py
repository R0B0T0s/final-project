import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError

from accounts.models import AccountReport, InviteCode
from items.models import Claim, Item, RejectionNotice


def _counts():
    return {
        "users": get_user_model().objects.count(),
        "items": Item.objects.count(),
        "claims": Claim.objects.count(),
        "notices": RejectionNotice.objects.count(),
        "reports": AccountReport.objects.count(),
        "invites": InviteCode.objects.count(),
    }


@pytest.mark.django_db
def test_running_seed_twice_does_not_duplicate_data(settings, admin):
    settings.DEBUG = True

    call_command("seed_demo")
    first = _counts()
    assert first["items"] > 0

    call_command("seed_demo")
    assert _counts() == first


@pytest.mark.django_db
def test_seed_refuses_to_run_when_debug_is_off(settings, admin):
    settings.DEBUG = False
    before = _counts()

    with pytest.raises(CommandError, match="DEBUG"):
        call_command("seed_demo")

    assert _counts() == before


@pytest.mark.django_db
def test_seed_covers_every_status_location_and_demo_scenario(settings, admin):
    settings.DEBUG = True

    call_command("seed_demo")

    assert set(Item.objects.values_list("status", flat=True)) == set(Item.Status)
    assert set(Item.objects.values_list("location", flat=True)) == set(Item.Location)
    assert 18 <= Item.objects.count() <= 22
    claim_statuses = set(Claim.objects.values_list("status", flat=True))
    assert {Claim.Status.ACTIVE, Claim.Status.REJECTED} <= claim_statuses
    assert RejectionNotice.objects.filter(dismissed=False).exists()
    assert AccountReport.objects.filter(status=AccountReport.Status.PENDING).exists()
    assert InviteCode.objects.filter(used_at__isnull=True).exists()

    User = get_user_model()
    roles = set(User.objects.exclude(pk=admin.pk).values_list("role", flat=True))
    assert roles == {User.Role.STUDENT, User.Role.FACULTY}
    assert User.objects.get(username="alex").check_password("demo-pass-123")


@pytest.mark.django_db
def test_seed_requires_an_admin_and_creates_nothing_without_one(settings):
    settings.DEBUG = True

    with pytest.raises(CommandError, match="createsuperuser"):
        call_command("seed_demo")

    assert _counts()["users"] == 0
    assert _counts()["items"] == 0
