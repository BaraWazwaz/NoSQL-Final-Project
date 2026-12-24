from __future__ import annotations

from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field, model_validator

# Request bodies set this so a misspelled field is an error instead of being silently ignored.
# Stored models keep pydantic's default (ignore unknown fields) so documents written by
# another version or tool still load.
FORBID_UNKNOWN = ConfigDict(extra="forbid")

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
        if lang == "ar":
            return self.ar or self.en or ""
        else:
            return self.en or self.ar or ""


class GeoPoint(BaseModel):
    """Used by the frontend for maps and directions (Google Maps destination=lat,lng)."""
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


def paginate(rows: list[T], limit: int, offset: int) -> Page[T]:
    """Slice an already filtered and sorted list into a Page."""
    items = rows[offset:offset + limit]
    more = offset + limit < len(rows)
    return Page(items=items, limit=limit, offset=offset, next_offset=offset + limit if more else None)
