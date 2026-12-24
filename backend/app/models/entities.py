"""Stored entities and the request bodies that create them.

Naming: `XIn` is what a client sends, `X` is what is stored and returned.
Money is an integer number of whole ILS everywhere.
"""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import Field, field_validator, model_validator

from .common import Entity, GeoPoint, InModel, LocalizedText, Model, PhotoMeta
from .enums import (
    BookableType,
    BookingStatus,
    ReviewTarget,
    Role,
    Sentiment,
    SiteCategory,
    TourStatus,
)

# --------------------------------------------------------------------- accounts


class AccountIn(InModel):
    role: Role = Role.VISITOR
    name: LocalizedText
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    bio: LocalizedText | None = None
    photos: list[PhotoMeta] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=lambda: ["ar"], description="Languages spoken / preferred")
    # VISITOR
    interests: list[str] = Field(default_factory=list)
    preferred_locale: Literal["ar", "en"] = "ar"
    # GUIDE
    expertise_site_ids: list[str] = Field(default_factory=list)
    services: list[LocalizedText] = Field(default_factory=list)


class Account(AccountIn, Entity):
    model_config = Model.model_config


class AccountPatch(InModel):
    name: LocalizedText | None = None
    bio: LocalizedText | None = None
    photos: list[PhotoMeta] | None = None
    languages: list[str] | None = None
    interests: list[str] | None = None
    preferred_locale: Literal["ar", "en"] | None = None
    expertise_site_ids: list[str] | None = None
    services: list[LocalizedText] | None = None


# ------------------------------------------------------------------- cities etc


class CityIn(InModel):
    name: LocalizedText
    region: LocalizedText | None = None
    location: GeoPoint


class City(CityIn, Entity):
    model_config = Model.model_config


class CityRef(Model):
    """The city as embedded inside sites and guesthouses (kept in sync by CatalogService)."""
    id: str
    name: LocalizedText
    region: LocalizedText | None = None


class NearbyRef(Model):
    """Embedded summary of a neighbouring site or guesthouse."""
    id: str
    name: LocalizedText
    distance_km: float


# ------------------------------------------------------------------------ sites


class SiteBase(InModel):
    name: LocalizedText
    description: LocalizedText
    category: SiteCategory
    location: GeoPoint
    photos: list[PhotoMeta] = Field(default_factory=list)


class SiteIn(SiteBase):
    city_id: str


class Site(SiteBase, Entity):
    model_config = Model.model_config
    city: CityRef
    nearby_sites: list[NearbyRef] = Field(default_factory=list)
    nearby_guesthouses: list[NearbyRef] = Field(default_factory=list)


# ----------------------------------------------------------------- guesthouses


class Contact(Model):
    line_name: str
    contact_method: str = Field(description="e.g. phone, whatsapp, email")
    contact_address: str


class RoomType(Model):
    id: str
    name: LocalizedText
    persons_per_room: int = Field(ge=1)
    rooms_total: int = Field(ge=1)
    price_per_night: int = Field(ge=0)


class GuestHouseBase(InModel):
    name: LocalizedText
    description: LocalizedText
    location: GeoPoint
    photos: list[PhotoMeta] = Field(default_factory=list)
    services: list[LocalizedText] = Field(default_factory=list)
    contacts: list[Contact] = Field(default_factory=list)
    room_types: list[RoomType] = Field(min_length=1)


class GuestHouseIn(GuestHouseBase):
    city_id: str


class GuestHouse(GuestHouseBase, Entity):
    model_config = Model.model_config
    city: CityRef
    nearby_sites: list[NearbyRef] = Field(default_factory=list)
    nearby_guesthouses: list[NearbyRef] = Field(default_factory=list)


# ------------------------------------------------------------------------ tours


class TourIn(InModel):
    title: LocalizedText
    description: LocalizedText
    guide_id: str
    site_ids: list[str] = Field(min_length=1)
    starts_at: datetime
    ends_at: datetime
    capacity: int = Field(ge=1)
    price_per_person: int = Field(ge=0)
    photos: list[PhotoMeta] = Field(default_factory=list)

    @model_validator(mode="after")
    def _order(self):
        if self.ends_at <= self.starts_at:
            raise ValueError("ends_at must be after starts_at")
        return self


class TourSiteRef(Model):
    id: str
    name: LocalizedText


class Tour(TourIn, Entity):
    model_config = Model.model_config
    status: TourStatus = TourStatus.SCHEDULED
    guide_name: LocalizedText | None = None
    sites: list[TourSiteRef] = Field(default_factory=list)


class TourView(Tour):
    """Tour plus live availability (never cached)."""
    seats_left: int


# --------------------------------------------------------------------- bookings


class BookingIn(InModel):
    listing_type: BookableType
    listing_id: str
    units: int = Field(ge=1, description="Tour: number of people. Guesthouse: number of rooms.")
    # Guesthouse only
    room_type_id: str | None = None
    guests: int | None = Field(default=None, ge=1, description="Guesthouse only: people staying")
    arrival: datetime | None = None
    departure: datetime | None = None


class Booking(Entity):
    account_id: str
    listing_type: BookableType
    listing_id: str
    listing_title: LocalizedText
    room_type_id: str | None = None
    units: int
    guests: int
    window_start: datetime
    window_end: datetime
    total_amount: int
    currency: str = "ILS"
    status: BookingStatus
    idempotency_key: str
    fingerprint: str
    expires_at: datetime | None = None
    paid_at: datetime | None = None
    attended_at: datetime | None = None
    cancelled_at: datetime | None = None
    cancelled_by: str | None = None
    refund_amount: int | None = None


# ---------------------------------------------------------------------- reviews


class ReviewIn(InModel):
    booking_id: str
    target_type: ReviewTarget
    target_id: str
    rating: int = Field(ge=1, le=5)
    text: str = Field(default="", max_length=4000)
    lang: Literal["ar", "en"] = "ar"


class ReviewPatch(InModel):
    rating: int | None = Field(default=None, ge=1, le=5)
    text: str | None = Field(default=None, max_length=4000)


class Review(Entity):
    booking_id: str
    account_id: str
    reviewer_name: LocalizedText | None = None
    target_type: ReviewTarget
    target_id: str
    rating: int
    sentiment: Sentiment
    text: str = ""
    lang: str = "ar"


def sentiment_of(rating: int) -> Sentiment:
    return Sentiment.POSITIVE if rating >= 4 else Sentiment.NEGATIVE if rating <= 2 else Sentiment.NEUTRAL
