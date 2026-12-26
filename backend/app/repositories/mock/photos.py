"""Photo files on the local disk."""

from __future__ import annotations

from pathlib import Path

from ...tracing import traced
from ...models.common import PhotoMeta
from .. import abstract


@traced
class MockPhotoRepository(abstract.PhotoRepository):
    """Keeps files in a folder that git ignores and that the app serves at /media."""

    def __init__(self, folder: str | Path = "media") -> None:
        self.folder = Path(folder)

    def store_photo(self, filename, content):
        self.folder.mkdir(parents=True, exist_ok=True)
        (self.folder / filename).write_bytes(content)
        return PhotoMeta(url=f"/media/{filename}")
