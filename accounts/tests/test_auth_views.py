import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

User = get_user_model()


@pytest.mark.django_db
def test_signup_creates_logged_in_student_without_email_field(client):
    form_page = client.get(reverse("accounts:signup"))
    assert b'name="email"' not in form_page.content

    response = client.post(
        reverse("accounts:signup"),
        {
            "username": "sam",
            "password1": "campus-pass-123",
            "password2": "campus-pass-123",
        },
    )

    assert response.status_code == 302
    user = User.objects.get(username="sam")
    assert user.role == User.Role.STUDENT
    assert int(client.session["_auth_user_id"]) == user.pk


@pytest.mark.django_db
def test_visitor_on_login_required_page_is_sent_to_login_with_prompt(client):
    my_posts = reverse("items:my_posts")

    response = client.get(my_posts, follow=True)

    assert response.redirect_chain == [
        (f"{reverse('accounts:login')}?next={my_posts}", 302)
    ]
    assert b"Please log in to continue." in response.content


@pytest.mark.django_db
def test_side_menu_reflects_logged_in_state(client):
    login_link = f'href="{reverse("accounts:login")}"'.encode()
    signup_link = f'href="{reverse("accounts:signup")}"'.encode()
    logout_form = f'<form method="post" action="{reverse("accounts:logout")}"'.encode()

    anonymous = client.get(reverse("items:list")).content
    assert login_link in anonymous
    assert signup_link in anonymous
    assert logout_form not in anonymous

    client.force_login(User.objects.create_user(username="sam", password="x"))
    member = client.get(reverse("items:list")).content
    assert b"sam" in member
    assert logout_form in member
    assert login_link not in member
    assert signup_link not in member


@pytest.mark.django_db
def test_login_and_post_logout(client):
    user = User.objects.create_user(username="sam", password="campus-pass-123")

    response = client.post(
        reverse("accounts:login"),
        {"username": "sam", "password": "campus-pass-123"},
    )
    assert response.status_code == 302
    assert int(client.session["_auth_user_id"]) == user.pk

    response = client.post(reverse("accounts:logout"))
    assert response.status_code == 302
    assert "_auth_user_id" not in client.session


@pytest.mark.django_db
def test_login_redirects_back_to_next(client):
    User.objects.create_user(username="sam", password="campus-pass-123")
    my_posts = reverse("items:my_posts")

    response = client.post(
        f"{reverse('accounts:login')}?next={my_posts}",
        {"username": "sam", "password": "campus-pass-123", "next": my_posts},
    )

    assert response.url == my_posts


@pytest.mark.django_db
def test_logout_rejects_get(client):
    user = User.objects.create_user(username="sam", password="x")
    client.force_login(user)

    response = client.get(reverse("accounts:logout"))

    assert response.status_code == 405
    assert int(client.session["_auth_user_id"]) == user.pk


@pytest.mark.django_db
def test_signup_with_mismatched_passwords_creates_no_user(client):
    response = client.post(
        reverse("accounts:signup"),
        {"username": "sam", "password1": "campus-pass-123", "password2": "other"},
    )

    assert response.status_code == 200
    assert not User.objects.filter(username="sam").exists()
