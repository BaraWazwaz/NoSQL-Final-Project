"""PhotoRepository: the file is kept and its metadata comes back."""

from app.models.common import PhotoMeta
from app.repositories.mock import MockPhotoRepository


def test_a_saved_photo_is_kept_and_described(tmp_path):
    photo = MockPhotoRepository(str(tmp_path)).store_photo("a.png", b"x")

    assert isinstance(photo, PhotoMeta)
    assert photo.url.endswith("a.png")
    assert (tmp_path / "a.png").read_bytes() == b"x"
