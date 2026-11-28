import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from accounts.models import InviteCode

User = get_user_model()


@pytest.mark.django_db
def test_only_admin_can_view_and_generate_invite_codes(client):
    invites = reverse("accounts:invites")
    admin = User.objects.create_superuser(username="boss", password="x")

    # Visitors are sent to log in; nothing is created.
    response = client.post(invites)
    assert response.status_code == 302
    assert response.url.startswith(reverse("accounts:login"))

    # Students and Faculty are refused outright.
    for role in (User.Role.STUDENT, User.Role.FACULTY):
        client.force_login(User.objects.create_user(username=role, role=role))
        assert client.get(invites).status_code == 403
        assert client.post(invites).status_code == 403
    assert not InviteCode.objects.exists()

    # The Admin sees the page and can generate a code.
    client.force_login(admin)
    assert client.get(invites).status_code == 200
    client.post(invites)
    assert InviteCode.objects.get().created_by == admin


@pytest.mark.django_db
def test_signup_with_valid_invite_code_creates_faculty_and_uses_code(client):
    admin = User.objects.create_superuser(username="boss", password="x")
    invite = InviteCode.objects.create(created_by=admin)

    response = client.post(
        reverse("accounts:signup"),
        {
            "username": "prof",
            "password1": "campus-pass-123",
            "password2": "campus-pass-123",
            "invite_code": invite.code,
        },
    )

    assert response.status_code == 302
    prof = User.objects.get(username="prof")
    assert prof.role == User.Role.FACULTY
    invite.refresh_from_db()
    assert invite.used_by == prof
    assert invite.used_at is not None


@pytest.mark.django_db
def test_signup_with_wrong_or_used_invite_code_shows_error_and_creates_no_user(
    client,
):
    admin = User.objects.create_superuser(username="boss", password="x")
    used = InviteCode.objects.create(created_by=admin)
    client.post(
        reverse("accounts:signup"),
        {
            "username": "first-prof",
            "password1": "campus-pass-123",
            "password2": "campus-pass-123",
            "invite_code": used.code,
        },
    )
    client.logout()
    users_before = User.objects.count()

    for bad_code in ("not-a-real-code", used.code):
        response = client.post(
            reverse("accounts:signup"),
            {
                "username": "sneaky",
                "password1": "campus-pass-123",
                "password2": "campus-pass-123",
                "invite_code": bad_code,
            },
        )

        assert response.status_code == 200
        assert response.context["form"].has_error("invite_code")
        assert User.objects.count() == users_before


@pytest.mark.django_db
def test_generated_codes_are_unique():
    admin = User.objects.create_superuser(username="boss", password="x")
    codes = {InviteCode.objects.create(created_by=admin).code for _ in range(20)}
    assert len(codes) == 20


@pytest.mark.django_db
def test_invite_list_shows_status_used_by_and_used_at(client):
    admin = User.objects.create_superuser(username="boss", password="x")
    unused = InviteCode.objects.create(created_by=admin)
    used = InviteCode.objects.create(created_by=admin)
    client.post(
        reverse("accounts:signup"),
        {
            "username": "prof",
            "password1": "campus-pass-123",
            "password2": "campus-pass-123",
            "invite_code": used.code,
        },
    )
    client.force_login(admin)

    page = client.get(reverse("accounts:invites")).content.decode()

    assert unused.code in page and used.code in page
    assert "Unused" in page and "Used" in page
    assert "prof" in page


@pytest.mark.django_db
def test_signup_page_has_optional_invite_code_field(client):
    page = client.get(reverse("accounts:signup")).content
    assert b'name="invite_code"' in page


@pytest.mark.django_db
def test_admin_menu_links_to_invite_codes_only_for_admin(client):
    link = f'href="{reverse("accounts:invites")}"'.encode()

    client.force_login(User.objects.create_user(username="fac", role="FACULTY"))
    assert link not in client.get(reverse("items:list")).content

    client.force_login(User.objects.create_superuser(username="boss", password="x"))
    assert link in client.get(reverse("items:list")).content
