"""Where uploaded photo files are kept."""

from __future__ import annotations

from abc import ABC, abstractmethod

from ...models.common import PhotoMeta


class PhotoRepository(ABC):
    """The uploaded files; the API serves them at /media/{filename}. The mock keeps them in the gitignored `media/` folder."""

    @abstractmethod
    def store_photo(self, filename: str, content: bytes, owner_id: str) -> PhotoMeta:
        """Store the file with the id of the account that uploaded it; return its metadata (`url` is what clients put in <img src>)."""

    @abstractmethod
    def photo_owner(self, filename: str) -> str | None:
        """The id of the uploader, or None when there is no such file."""

    @abstractmethod
    def delete_photo(self, filename: str) -> None:
        """Remove the file; nothing happens when there is none."""

    @abstractmethod
    def load_photo(self, filename: str) -> bytes | None:
        """The bytes of a stored file, or None when there is none with this name."""
