"""The small bodies that lists answer with: just enough to draw a card. Open the full thing by its id when more is needed."""

from __future__ import annotations

from pydantic import BaseModel, Field

from .common import LocalizedText, PhotoMeta
from .enums import Role


class PlaceRef(BaseModel):
    """A site or a guesthouse in a list, a search or a recommendation."""

    id: str
    name: LocalizedText
    city: str
    photo: PhotoMeta | None = Field(default=None, description="First photo of the gallery")


class AccountRef(BaseModel):
    """An account in a staff list."""

    id: str
    name: LocalizedText
    role: Role
    pfp: PhotoMeta | None = None
