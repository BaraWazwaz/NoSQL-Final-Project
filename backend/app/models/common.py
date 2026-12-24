from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Model(BaseModel):
    """Stored entities and responses. Unknown fields from the database are ignored,
    enums are stored as plain strings (so every database accepts them)."""
    model_config = ConfigDict(use_enum_values=True, extra="ignore")


class InModel(Model):
    """Request bodies: unknown fields are rejected so typos surface immediately."""
    model_config = ConfigDict(use_enum_values=True, extra="forbid")


class LocalizedText(Model):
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


class GeoPoint(Model):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


class PhotoMeta(Model):
    """Photos are metadata only; the files live elsewhere."""
    url: str
    caption: LocalizedText | None = None
    width: int | None = None
    height: int | None = None


class Metadata(Model):
    """Carried by every entity."""
    created_at: datetime
    updated_at: datetime
    created_by: str | None = None
    version: int = 1
    tags: list[str] = Field(default_factory=list)
    extra: dict[str, Any] = Field(default_factory=dict)


class Entity(Model):
    id: str
    metadata: Metadata
