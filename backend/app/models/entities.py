"""Stored entities and the request bodies that create them.

`XIn` is what a client sends; `X` is what is stored and returned. Shared fields live in `XFields`.
Money is an integer number of whole ILS.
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
    languages: list[str] = Field(default_factory=lambda: ["ar"])
    interests: list[str] = Field(default_factory=list)           # visitors
    expertise_site_ids: list[str] = Field(default_factory=list)  # guides
    services: list[LocalizedText] = Field(default_factory=list)  # guides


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
    expertise_site_ids: list[str] | None = None
    services: list[LocalizedText] | None = None


# ------------------------------------------------------------ cities and places


class CityFields(BaseModel):
    name: LocalizedText
    region: LocalizedText | None = None
    location: GeoPoint


class CityIn(CityFields):
    model_config = FORBID_UNKNOWN


class City(CityFields, Entity):
    pass


class CityRef(BaseModel):
    """The city embedded inside sites and guesthouses."""
    id: str
    name: LocalizedText
    region: LocalizedText | None = None


class NearbyRef(BaseModel):
    """A nearby site or guesthouse embedded inside a site or guesthouse."""
    id: str
    name: LocalizedText
    location: GeoPoint


class SiteFields(BaseModel):
    name: LocalizedText
    description: LocalizedText  # also embedded as a vector for semantic search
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
    photos: list[PhotoMeta] = Field(default_factory=list)


class GuestHouseFields(BaseModel):
    name: LocalizedText
    description: LocalizedText
    location: GeoPoint
    photos: list[PhotoMeta] = Field(default_factory=list)
    services: list[LocalizedText] = Field(default_factory=list)


class GuestHouseIn(GuestHouseFields):
    model_config = FORBID_UNKNOWN
    city_id: str
    nearby_site_ids: list[str] = Field(default_factory=list)
    nearby_guesthouse_ids: list[str] = Field(default_factory=list)


class GuestHouse(GuestHouseFields, Entity):
    contacts: list[Contact] = Field(default_factory=list)
    room_types: list[RoomType] = Field(default_factory=list, description="A guesthouse without room types cannot be booked yet")
    city: CityRef
    nearby_sites: list[NearbyRef] = Field(default_factory=list)
    nearby_guesthouses: list[NearbyRef] = Field(default_factory=list)


class RatingSummary(BaseModel):
    count: int
    average: float | None


class GuestHouseView(GuestHouse):
    rating: RatingSummary


# ------------------------------------------------------------------------ tours


class TourIn(BaseModel):
    """The guide is the account that sends it."""
    model_config = FORBID_UNKNOWN
    title: LocalizedText
    description: LocalizedText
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


class TourSiteRef(BaseModel):
    id: str
    name: LocalizedText


class Tour(Entity):
    title: LocalizedText
    description: LocalizedText
    guide_id: str
    guide_name: LocalizedText
    site_ids: list[str]
    sites: list[TourSiteRef]
    starts_at: datetime
    ends_at: datetime
    capacity: int
    price_per_person: int
    photos: list[PhotoMeta] = Field(default_factory=list)
    status: TourStatus = TourStatus.SCHEDULED


class TourView(Tour):
    seats_left: int
    booked: int = Field(description="People holding seats (pending payment, paid or attended)")


# --------------------------------------------------------------------- bookings


class BookingIn(BaseModel):
    model_config = FORBID_UNKNOWN
    listing_type: BookableType
    listing_id: str
    units: int = Field(ge=1, description="Tour: number of people. Guesthouse: number of rooms.")
    # Guesthouse only
    room_type_id: str | None = None
    guests: int | None = Field(default=None, ge=1)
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
    text: str = Field(min_length=3, max_length=4000, description="Its sentiment is deduced from this text")
    lang: Literal["ar", "en"] = "ar"


class ReviewPatch(BaseModel):
    model_config = FORBID_UNKNOWN
    rating: int | None = Field(default=None, ge=1, le=5)
    text: str | None = Field(default=None, min_length=3, max_length=4000)


class ReviewView(Entity):
    """What clients get. The numeric sentiment score never leaves the server: clients ask for an order or a label instead."""
    booking_id: str
    account_id: str
    reviewer_name: LocalizedText
    target_type: ReviewTarget
    target_id: str
    rating: int
    text: str
    lang: str
    sentiment: Sentiment
    created_at: datetime
    edited_at: datetime | None = None


class Review(ReviewView):
    """The stored review: also keeps the score (-1 very negative .. +1 very positive) so the database can sort by it."""
    sentiment_score: float

    def public(self) -> ReviewView:
        return ReviewView.model_validate(self.model_dump(exclude={"sentiment_score"}))
