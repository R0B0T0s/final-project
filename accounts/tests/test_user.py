from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

User = get_user_model()


@pytest.mark.django_db
def test_createsuperuser_creates_admin_role_with_staff_and_superuser_flags():
    admin = User.objects.create_superuser(username="boss", password="pw-12345!")

    assert admin.role == User.Role.ADMIN
    assert admin.is_staff
    assert admin.is_superuser


@pytest.mark.parametrize(
    ("suspended_until", "expected"),
    [
        (None, False),
        (timedelta(minutes=-1), False),
        (timedelta(minutes=1), True),
    ],
    ids=["never-suspended", "suspension-ended", "suspension-active"],
)
def test_is_suspended_only_while_suspended_until_is_in_the_future(
    suspended_until, expected
):
    if suspended_until is not None:
        suspended_until = timezone.now() + suspended_until
    user = User(username="sam", suspended_until=suspended_until)

    assert user.is_suspended is expected
