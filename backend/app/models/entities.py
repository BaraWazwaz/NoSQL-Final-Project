"""Stored entities and the request bodies that create them.

Naming: `XIn` is what a client sends; `X` is what is stored and returned. Both are built from a
shared `XFields` class so a field is declared once. Money is an integer number of whole ILS.
"""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from .common import FORBID_UNKNOWN, Entity, GeoPoint, LocalizedText, PhotoMeta
from .enums import BookableType, BookingStatus, ReviewTarget, Role, Sentiment, TourStatus

# --------------------------------------------------------------------- accounts


class AccountFields(BaseModel):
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


class AccountIn(AccountFields):
    model_config = FORBID_UNKNOWN
    role: Role = Role.VISITOR


class Account(AccountFields, Entity):
    role: Role


class AccountPatch(BaseModel):
    model_config = FORBID_UNKNOWN
    name: LocalizedText | None = None
    bio: LocalizedText | None = None
    photos: list[PhotoMeta] | None = None
    languages: list[str] | None = None
    interests: list[str] | None = None
    preferred_locale: Literal["ar", "en"] | None = None
    expertise_site_ids: list[str] | None = None
    services: list[LocalizedText] | None = None


# ------------------------------------------------------------------- cities etc


class CityFields(BaseModel):
    name: LocalizedText
    region: LocalizedText | None = None
    location: GeoPoint


class CityIn(CityFields):
    model_config = FORBID_UNKNOWN


class City(CityFields, Entity):
    pass


class CityRef(BaseModel):
    """The city as embedded inside sites and guesthouses (kept in sync by CityService)."""
    id: str
    name: LocalizedText
    region: LocalizedText | None = None


class NearbyRef(BaseModel):
    """Embedded summary of a nearby site or guesthouse. `location` is there so the frontend can
    offer directions without another request. Kept in sync by the services that own the target."""
    id: str
    name: LocalizedText
    location: GeoPoint


# ------------------------------------------------------------------------ sites


class SiteFields(BaseModel):
    name: LocalizedText
    description: LocalizedText = Field(description="Also embedded into the vector database for semantic search and preference matching")
    location: GeoPoint
    photos: list[PhotoMeta] = Field(default_factory=list)


class SiteIn(SiteFields):
    model_config = FORBID_UNKNOWN
    city_id: str
    nearby_site_ids: list[str] = Field(default_factory=list, description="Chosen by hand by the desk")
    nearby_guesthouse_ids: list[str] = Field(default_factory=list, description="Chosen by hand by the desk")


class Site(SiteFields, Entity):
    city: CityRef
    nearby_sites: list[NearbyRef] = Field(default_factory=list)
    nearby_guesthouses: list[NearbyRef] = Field(default_factory=list)


# ----------------------------------------------------------------- guesthouses


class Contact(BaseModel):
    line_name: str
    contact_method: str = Field(description="e.g. phone, whatsapp, email")
    contact_address: str


class RoomType(BaseModel):
    id: str
    name: LocalizedText
    persons_per_room: int = Field(ge=1)
    rooms_total: int = Field(ge=1)
    price_per_night: int = Field(ge=0)


class GuestHouseFields(BaseModel):
    name: LocalizedText
    description: LocalizedText
    location: GeoPoint
    photos: list[PhotoMeta] = Field(default_factory=list)
    services: list[LocalizedText] = Field(default_factory=list)
    contacts: list[Contact] = Field(default_factory=list)
    room_types: list[RoomType] = Field(min_length=1)


class GuestHouseIn(GuestHouseFields):
    model_config = FORBID_UNKNOWN
    city_id: str
    nearby_site_ids: list[str] = Field(default_factory=list)
    nearby_guesthouse_ids: list[str] = Field(default_factory=list)


class GuestHouse(GuestHouseFields, Entity):
    city: CityRef
    nearby_sites: list[NearbyRef] = Field(default_factory=list)
    nearby_guesthouses: list[NearbyRef] = Field(default_factory=list)


# ------------------------------------------------------------------------ tours


class TourFields(BaseModel):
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


class TourIn(TourFields):
    model_config = FORBID_UNKNOWN


class TourSiteRef(BaseModel):
    id: str
    name: LocalizedText


class Tour(TourFields, Entity):
    status: TourStatus = TourStatus.SCHEDULED
    guide_name: LocalizedText | None = None
    sites: list[TourSiteRef] = Field(default_factory=list)


class TourView(Tour):
    """Tour plus live availability (never cached)."""
    seats_left: int


# --------------------------------------------------------------------- bookings


class BookingIn(BaseModel):
    model_config = FORBID_UNKNOWN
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
    created_at: datetime
    expires_at: datetime | None = None
    paid_at: datetime | None = None
    attended_at: datetime | None = None
    cancelled_at: datetime | None = None
    cancelled_by: str | None = None
    refund_amount: int | None = None


# ---------------------------------------------------------------------- reviews


class ReviewIn(BaseModel):
    model_config = FORBID_UNKNOWN
    booking_id: str
    target_type: ReviewTarget
    target_id: str
    rating: int = Field(ge=1, le=5)
    text: str = Field(min_length=3, max_length=4000, description="Its sentiment is deduced from this text, not declared")
    lang: Literal["ar", "en"] = "ar"


class ReviewPatch(BaseModel):
    model_config = FORBID_UNKNOWN
    rating: int | None = Field(default=None, ge=1, le=5)
    text: str | None = Field(default=None, min_length=3, max_length=4000)


class Review(Entity):
    booking_id: str
    account_id: str
    reviewer_name: LocalizedText | None = None
    target_type: ReviewTarget
    target_id: str
    rating: int
    sentiment: Sentiment
    text: str
    lang: str = "ar"
    created_at: datetime
    edited_at: datetime | None = None
