"""What the services receive (built from the request forms in api/forms.py)."""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, Field

from .common import GeoPoint, LocalizedText, PhotoMeta
from .enums import BookableType, ReviewTarget


class PlaceIn(BaseModel):
    name: LocalizedText
    description: LocalizedText
    location: GeoPoint
    city: str
    photos: list[PhotoMeta] = Field(default_factory=list)
    nearby_site_ids: list[str] = Field(default_factory=list)
    nearby_guesthouse_ids: list[str] = Field(default_factory=list)


class GuestHouseIn(PlaceIn):
    services: list[LocalizedText] = Field(default_factory=list)


class RoomIn(BaseModel):
    name: LocalizedText
    description: LocalizedText
    persons_per_room: int
    price_per_night: int
    photos: list[PhotoMeta] = Field(default_factory=list)
    available_from: date
    available_to: date = Field(description="Last free night, inclusive")


class TourIn(BaseModel):
    title: LocalizedText
    description: LocalizedText
    site_ids: list[str]
    starts_at: datetime
    ends_at: datetime
    capacity: int
    price_per_person: int
    photos: list[PhotoMeta] = Field(default_factory=list)


class BookingRequest(BaseModel):
    listing_type: BookableType
    listing_id: str
    room_id: str | None = None
    arrival: datetime | None = None
    departure: datetime | None = None


class ReviewIn(BaseModel):
    booking_id: str
    target_type: ReviewTarget
    target_id: str
    rating: int
    text: str
    lang: str


class ProfilePatch(BaseModel):
    """Only the fields the account type has may be set."""

    name: LocalizedText | None = None
    bio: LocalizedText | None = None
    pfp: PhotoMeta | None = None
    interests: list[str] | None = None
    expertise_site_ids: list[str] | None = None
