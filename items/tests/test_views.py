import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_browse_page_renders_layout_shell_for_visitors(client):
    response = client.get(reverse("items:list"))

    assert response.status_code == 200
    assert "base.html" in [t.name for t in response.templates]
    assert b"Campus Lost &amp; Found" in response.content
