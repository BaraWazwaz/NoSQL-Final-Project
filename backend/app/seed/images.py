"""The pictures of the sample data: a few drawn illustrations, stored once as photos and shared by the galleries of places, rooms and tours."""

from __future__ import annotations

import hashlib
from pathlib import Path

from ..models.common import PhotoMeta
from ..repositories.abstract import PhotoRepository

FOLDER = Path(__file__).parent / "images"
OWNER = "seed"  # nobody's upload: only the desk and the admin may change them
ROOMS = ("room-bed", "room-window")
PLACES = tuple(sorted(f.stem for f in FOLDER.glob("*.jpg") if f.stem not in ROOMS))


def digest(text: str) -> str:
    return hashlib.md5(text.encode()).hexdigest()


def gallery(key: str, rooms: bool = False, count: int = 3) -> list[PhotoMeta]:
    """`count` pictures for the listing `key`, the same ones every time (a room gets pictures of rooms)."""
    pool = ROOMS if rooms else PLACES
    first = int(digest(key)[:8], 16) % len(pool)
    names = [pool[(first + i) % len(pool)] for i in range(min(count, len(pool)))]
    return [PhotoMeta(url=f"/media/{digest(n)}.jpg", width=960, height=540) for n in names]


def store_images(photos: PhotoRepository) -> None:
    """Writes the pictures into the photo store (Firestore, or the media folder of the mock), under the names `gallery` points to."""
    for file in FOLDER.glob("*.jpg"):
        photos.store_photo(f"{digest(file.stem)}.jpg", file.read_bytes(), OWNER)
