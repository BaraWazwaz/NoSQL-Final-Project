"""Stored documents. `XRef` classes are the small copies embedded in other documents.

Every document that other documents embed has `referenced_at`: the paths ("tours/tour_1") of the documents holding a copy,
so a change can be pushed to all of them (services/references.py). Money is whole ILS, datetimes are UTC."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any, Literal, Union

from pydantic import BaseModel, Field, TypeAdapter, field_validator

from .date_ranges import DateRange, to_ranges
from .common import Entity, GeoPoint, LocalizedText, PhotoMeta
from .enums import BookableType, BookingStatus, ContactMethod, ReviewTarget, Role, Sentiment, TourStatus


def to_document(model: BaseModel) -> dict:
    """What a repository stores: the JSON of the model INCLUDING `referenced_at`, which a plain model_dump leaves out."""
    doc = model.model_dump(mode="json")
    if isinstance(model, Referenced):
        doc["referenced_at"] = list(model.referenced_at)
    return doc


class Referenced(BaseModel):
    referenced_at: list[str] = Field(
        default_factory=list, exclude=True, description="Internal, never in a response or a plain dump; see to_document"
    )


# ------------------------------------------------------------------ embedded copies
class VisitorRef(BaseModel):
    id: str
    name: LocalizedText
    pfp: PhotoMeta | None = None


class GuideRef(BaseModel):
    id: str
    name: LocalizedText
    pfp: PhotoMeta | None = None


class SiteRef(BaseModel):
    id: str
    name: LocalizedText
    photo: PhotoMeta | None = Field(default=None, description="First photo of the gallery")


class NearbyRef(BaseModel):
    """A nearby site or guesthouse, embedded in a site or guesthouse."""

    id: str
    name: LocalizedText
    preview: PhotoMeta | None = None


class ListingRef(BaseModel):
    id: str
    title: LocalizedText
    type: BookableType
    room_id: str | None = Field(default=None, description="Guesthouse bookings only")


# ------------------------------------------------------------------ accounts (one class per role)
class AccountBase(Entity):
    name: LocalizedText
    email: str


class Visitor(AccountBase, Referenced):
    role: Literal[Role.VISITOR] = Role.VISITOR
    bio: LocalizedText | None = None
    pfp: PhotoMeta | None = None
    interests: list[str] = Field(default_factory=list)


class Guide(AccountBase, Referenced):
    role: Literal[Role.GUIDE] = Role.GUIDE
    bio: LocalizedText | None = None
    pfp: PhotoMeta | None = None
    expertise: list[SiteRef] = Field(default_factory=list)


class Desk(AccountBase):
    role: Literal[Role.DESK] = Role.DESK


class Analyst(AccountBase):
    role: Literal[Role.ANALYST] = Role.ANALYST


class Admin(AccountBase):
    role: Literal[Role.ADMIN] = Role.ADMIN


Account = Union[Visitor, Guide, Desk, Analyst, Admin]
account_adapter: TypeAdapter[Account] = TypeAdapter(
    Annotated[Account, Field(discriminator="role")]
)  # for repositories that read raw documents


# ------------------------------------------------------------------ sites and guesthouses
class Site(Entity, Referenced):
    name: LocalizedText
    description: LocalizedText
    location: GeoPoint
    city: str
    photos: list[PhotoMeta] = Field(default_factory=list)
    nearby_sites: list[NearbyRef] = Field(default_factory=list)
    nearby_guesthouses: list[NearbyRef] = Field(default_factory=list)


class Contact(BaseModel):
    line_name: LocalizedText
    contact_method: ContactMethod
    contact_address: str


class Room(BaseModel):
    id: str
    name: LocalizedText
    description: LocalizedText
    persons_per_room: int
    available_dates: list[DateRange] = Field(
        default_factory=list, description="Nights still free, as inclusive ranges (UTC midnight of each date)"
    )
    price_per_night: int
    photos: list[PhotoMeta] = Field(default_factory=list)

    @field_validator("available_dates", mode="before")
    @classmethod
    def read_one_date_per_night(cls, value: Any) -> Any:
        """Rooms saved before ranges existed hold one date per night: pack them, so old documents still load."""
        if isinstance(value, list) and value and not isinstance(value[0], (dict, DateRange)):
            return to_ranges(datetime.fromisoformat(d) if isinstance(d, str) else d for d in value)
        return value


class GuestHouse(Entity, Referenced):
    name: LocalizedText
    description: LocalizedText
    location: GeoPoint
    city: str
    photos: list[PhotoMeta] = Field(default_factory=list)
    services: list[LocalizedText] = Field(default_factory=list)
    contacts: list[Contact] = Field(default_factory=list)
    rooms: list[Room] = Field(default_factory=list)
    nearby_sites: list[NearbyRef] = Field(default_factory=list)
    nearby_guesthouses: list[NearbyRef] = Field(default_factory=list)


class RatingSummary(BaseModel):
    count: int
    average: float | None


class GuestHouseView(GuestHouse):
    rating: RatingSummary


# ------------------------------------------------------------------ tours
class Tour(Entity, Referenced):
    title: LocalizedText
    description: LocalizedText
    guide: GuideRef
    sites: list[SiteRef]
    starts_at: datetime
    ends_at: datetime
    capacity: int
    participants: list[VisitorRef] = Field(default_factory=list, description="Visitors holding a seat")
    price_per_person: int
    photos: list[PhotoMeta] = Field(default_factory=list)
    status: TourStatus = TourStatus.SCHEDULED


class TourDetails(BaseModel):
    """What a tour page shows to anybody: how many seats are taken, whether the signed-in account holds one, never who does."""

    id: str
    title: LocalizedText
    description: LocalizedText
    guide: GuideRef
    sites: list[SiteRef]
    starts_at: datetime
    ends_at: datetime
    capacity: int
    price_per_person: int
    photos: list[PhotoMeta]
    status: TourStatus
    seats_taken: int
    seats_left: int
    booked: bool = Field(description="True when the signed-in account holds a seat")


# ------------------------------------------------------------------ bookings and reviews
class Booking(Entity):
    status: BookingStatus
    visitor: VisitorRef
    listing: ListingRef
    window_start: datetime
    window_end: datetime
    total_invoice_ils: int
    created_at: datetime
    expires_at: datetime | None = None
    paid_at: datetime | None = None
    attended_at: datetime | None = None
    cancelled_at: datetime | None = None
    cancelled_by: str | None = None
    refund_amount: int | None = None


class Review(Entity):
    booking_id: str
    commentor: VisitorRef
    target_type: ReviewTarget
    target_id: str
    rating: int
    text: str
    lang: str
    sentiment: Sentiment
    created_at: datetime
    edited_at: datetime | None = None
    sentiment_score: float | None = Field(default=None, description="-1 .. +1; only analysts and admins get the number")
