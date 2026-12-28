"""The small bodies that lists answer with: just enough to draw a card. Open the full thing by its id when more is needed."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from .common import LocalizedText, PhotoMeta
from .entities import GuideRef, ListingRef, VisitorRef
from .enums import BookingStatus, MetricKind, ReviewTarget, Role, TourStatus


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


class TourRef(BaseModel):
    """A tour in a list. Who holds the seats is not here: only `seats_left`."""

    id: str
    title: LocalizedText
    photo: PhotoMeta | None = Field(default=None, description="First photo of the gallery")
    guide: GuideRef
    starts_at: datetime
    ends_at: datetime
    price_per_person: int
    seats_left: int
    status: TourStatus


class BookingRef(BaseModel):
    """A booking in a list: what it is, for whom, when, how much, and its state."""

    id: str
    status: BookingStatus
    visitor: VisitorRef
    listing: ListingRef
    window_start: datetime
    window_end: datetime
    total_invoice_ils: int
    expires_at: datetime | None = Field(default=None, description="Payment deadline while PENDING_PAYMENT")


class TargetRef(BaseModel):
    """What a dashboard row is about: a tour, site, guesthouse or (for ratings) a guide."""

    id: str
    type: ReviewTarget
    title: LocalizedText
    photo: PhotoMeta | None = Field(default=None, description="First photo, or the guide's picture")


class TopListing(BaseModel):
    """One row of the most viewed / booked / attended / reviewed listings."""

    listing: TargetRef
    kind: MetricKind
    count: int = Field(
        description="Events of this kind in the range (signed: undone bookings and reviews are taken off)"
    )


class TopRated(BaseModel):
    """One row of the best rated targets."""

    target: TargetRef
    review_count: int
    average_rating: float
