"""Photo files on the local disk."""

from __future__ import annotations

from pathlib import Path

from ...tracing import traced
from ...models.common import PhotoMeta
from .. import abstract


@traced
class MockPhotoRepository(abstract.PhotoRepository):
    """Keeps files in a folder that git ignores."""

    def __init__(self, folder: str | Path = "media") -> None:
        self.folder = Path(folder)

    def store_photo(self, filename, content, owner_id):
        self.folder.mkdir(parents=True, exist_ok=True)
        (self.folder / filename).write_bytes(content)
        (self.folder / f"{filename}.owner").write_text(owner_id)  # the uploader sits beside the file
        return PhotoMeta(url=f"/media/{filename}")

    def photo_owner(self, filename):
        owner = self.folder / f"{filename}.owner"
        return owner.read_text() if owner.is_file() else None

    def delete_photo(self, filename):
        (self.folder / filename).unlink(missing_ok=True)
        (self.folder / f"{filename}.owner").unlink(missing_ok=True)

    def load_photo(self, filename):
        file = self.folder / filename
        return file.read_bytes() if file.is_file() else None
