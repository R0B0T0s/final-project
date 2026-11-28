import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_pending_detail_is_hidden_except_from_owner_and_moderators(
    client, student, other_student, faculty, admin, make_item
):
    item = make_item(owner=student)  # PENDING by default
    url = reverse("items:detail", args=[item.pk])

    # Visitors and other Students get "not found".
    assert client.get(url).status_code == 404
    client.force_login(other_student)
    assert client.get(url).status_code == 404

    # The owner, Faculty and the Admin can open it.
    for viewer in (student, faculty, admin):
        client.force_login(viewer)
        response = client.get(url)
        assert response.status_code == 200, viewer.username
        assert b"Black wallet" in response.content
