import pytest


@pytest.fixture(autouse=True)
def _media_in_tmp_dir(settings, tmp_path):
    """Keep uploaded files from tests out of the real media folder."""
    settings.MEDIA_ROOT = tmp_path / "media"
