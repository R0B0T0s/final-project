import pytest
from django.urls import reverse

from items.models import RejectionNotice


@pytest.fixture
def notice(student, faculty, make_item):
    return make_item(owner=student, title="Junk post").reject(faculty, "Blurry photo")


@pytest.mark.django_db
def test_my_posts_shows_rejection_notice_with_reason(client, student, notice):
    client.force_login(student)

    content = client.get(reverse("items:my_posts")).content.decode()

    assert "Junk post" in content
    assert "Blurry photo" in content


@pytest.mark.django_db
def test_dismissing_a_notice_hides_it(client, student, notice):
    client.force_login(student)
    url = reverse("items:dismiss_notice", args=[notice.pk])

    assert client.get(url).status_code == 405
    response = client.post(url)

    assert response.url == reverse("items:my_posts")
    notice.refresh_from_db()
    assert notice.dismissed is True
    assert "Blurry photo" not in client.get(reverse("items:my_posts")).content.decode()


@pytest.mark.django_db
def test_cannot_dismiss_another_users_notice(client, other_student, notice):
    client.force_login(other_student)

    response = client.post(reverse("items:dismiss_notice", args=[notice.pk]))

    assert response.status_code == 404
    assert RejectionNotice.objects.get().dismissed is False
