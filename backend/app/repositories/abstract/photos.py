"""Where uploaded photo files are kept."""

from __future__ import annotations

from abc import ABC, abstractmethod

from ...models.common import PhotoMeta


class PhotoRepository(ABC):
    """The uploaded files; the API serves them at /media/{filename}. The mock keeps them in the gitignored `media/` folder."""

    @abstractmethod
    def store_photo(self, filename: str, content: bytes) -> PhotoMeta:
        """Store the file and return its metadata (`url` is what clients put in <img src>)."""

    @abstractmethod
    def load_photo(self, filename: str) -> bytes | None:
        """The bytes of a stored file, or None when there is none with this name."""
