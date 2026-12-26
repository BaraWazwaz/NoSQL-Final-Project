"""The form for creating a tour."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated
from fastapi import Form
from pydantic import BaseModel, Field

from ...models.inputs import TourIn
from .fields import Id, Urls, photos, required


# ---------------------------------------------------------------- tours, bookings, reviews
class TourForm(BaseModel):
    title_ar: Annotated[str | None, Field(max_length=120)] = None
    title_en: Annotated[str | None, Field(max_length=120, examples=["Bethlehem and Herodion"])] = None
    description_ar: Annotated[str | None, Field(max_length=4000)] = None
    description_en: Annotated[
        str | None, Field(max_length=4000, examples=["The Nativity church, then Herod's hilltop fortress."])
    ] = None
    site_ids: Annotated[list[Id], Field(min_length=1, max_length=10)]
    starts_at: Annotated[datetime, Field(examples=["2027-01-15T09:00:00Z"])]
    ends_at: Annotated[datetime, Field(examples=["2027-01-15T14:00:00Z"])]
    capacity: Annotated[int, Field(ge=1, le=500, examples=[12])]
    price_per_person: Annotated[int, Field(ge=0, le=100000, examples=[150], description="ILS")]
    photo_urls: Urls = []

    def to_in(self) -> TourIn:
        return TourIn(
            title=required(self.title_ar, self.title_en),
            description=required(self.description_ar, self.description_en),
            site_ids=self.site_ids,
            starts_at=self.starts_at,
            ends_at=self.ends_at,
            capacity=self.capacity,
            price_per_person=self.price_per_person,
            photos=photos(self.photo_urls),
        )


TourFormData = Annotated[TourForm, Form()]
