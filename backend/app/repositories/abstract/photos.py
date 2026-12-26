"""Where uploaded photo files are kept."""

from __future__ import annotations

from abc import ABC, abstractmethod

from ...models.common import PhotoMeta


class PhotoRepository(ABC):
    """Object storage (Firestore storage). The mock keeps files in the gitignored `media/` folder."""

    @abstractmethod
    def store_photo(self, filename: str, content: bytes) -> PhotoMeta:
        """InMemoryCollection the file and return its metadata (`url` is what clients put in <img src>)."""
