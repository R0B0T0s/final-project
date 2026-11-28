import datetime

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone


@pytest.fixture(autouse=True)
def _media_in_tmp_dir(settings, tmp_path):
    """Keep uploaded files from tests out of the real media folder."""
    settings.MEDIA_ROOT = tmp_path / "media"


@pytest.fixture
def student(db):
    User = get_user_model()
    return User.objects.create_user(username="student", password="x")


@pytest.fixture
def other_student(db):
    User = get_user_model()
    return User.objects.create_user(username="other_student", password="x")


@pytest.fixture
def suspended_student(db):
    User = get_user_model()
    return User.objects.create_user(
        username="suspended_student",
        password="x",
        suspended_until=timezone.now() + datetime.timedelta(days=7),
    )


@pytest.fixture
def faculty(db):
    User = get_user_model()
    return User.objects.create_user(
        username="faculty", password="x", role=User.Role.FACULTY
    )


@pytest.fixture
def admin(db):
    User = get_user_model()
    return User.objects.create_superuser(username="admin", password="x")


@pytest.fixture
def make_item(db):
    """Build an item directly; pass `owner` and optionally `status` etc."""
    from items.models import Item

    def _make(owner, status=Item.Status.PENDING, **fields):
        defaults = {
            "type": Item.Type.FOUND,
            "title": "Black wallet",
            "description": "Leather wallet with a campus ID inside.",
            "location": Item.Location.LIBRARY,
            "date": timezone.localdate() - datetime.timedelta(days=1),
        }
        defaults.update(fields)
        return Item.objects.create(owner=owner, status=status, **defaults)

    return _make
