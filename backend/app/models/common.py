from __future__ import annotations

from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, model_validator

# Request bodies set this so a misspelled field is an error instead of being silently ignored.
FORBID_UNKNOWN = ConfigDict(extra="forbid")

Lang = Literal["ar", "en"]
T = TypeVar("T")


class LocalizedText(BaseModel):
    """Every user-facing text exists in Arabic and/or English; the frontend picks by locale."""

    ar: str | None = None
    en: str | None = None

    @model_validator(mode="after")
    def _one_language(self):
        if not (self.ar or self.en):
            raise ValueError("at least one of 'ar' or 'en' is required")
        return self

    def pick(self, lang: str | None) -> str:
        first, second = (self.ar, self.en) if lang == "ar" else (self.en, self.ar)
        return first or second or ""

    def contains(self, needle: str) -> bool:
        needle = needle.casefold()
        return any(needle in (t or "").casefold() for t in (self.ar, self.en))


class GeoPoint(BaseModel):
    """For maps and directions: https://www.google.com/maps/dir/?api=1&destination=<lat>,<lng>"""

    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


class PhotoMeta(BaseModel):
    """Photos are metadata only; the files live elsewhere."""

    url: str
    caption: LocalizedText | None = None
    width: int | None = None
    height: int | None = None


class Entity(BaseModel):
    id: str


class Page(BaseModel, Generic[T]):
    """Every list endpoint returns this. Ask for the next page with `offset=next_offset`."""

    items: list[T]
    limit: int
    offset: int
    next_offset: int | None = Field(description="null on the last page")
