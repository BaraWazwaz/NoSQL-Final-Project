"""Request bodies as flat HTML-form fields, so /docs shows one box per field.

Every bilingual text is two fields (`name_ar`, `name_en`; at least one is needed), every list is a repeated field.
`to_in()` turns a form into the model the services use."""
from __future__ import annotations

from datetime import datetime
from itertools import zip_longest
from typing import Annotated, Literal

from fastapi import Form
from pydantic import BaseModel, Field

from ..models.common import GeoPoint, LocalizedText, PhotoMeta
from ..models.entities import (AccountIn, AccountPatch, BookingIn, CityIn, Contact, GuestHouseIn, ReviewIn, ReviewPatch, RoomType, SiteIn,
                               TourIn)
from ..models.enums import BookableType, ReviewTarget, Role


def text(ar: str | None, en: str | None) -> LocalizedText | None:
    return LocalizedText(ar=ar, en=en) if (ar or en) else None


def required(ar: str | None, en: str | None) -> LocalizedText:
    from ..errors import Invalid
    if (t := text(ar, en)) is None:
        raise Invalid("Give the text in Arabic, English or both")
    return t


def photos(urls: list[str] | None) -> list[PhotoMeta]:
    return [PhotoMeta(url=u) for u in urls or []]


def texts(ar: list[str] | None, en: list[str] | None) -> list[LocalizedText]:
    """Two lists, matched by position: services_ar[0] is the translation of services_en[0]."""
    return [t for a, e in zip_longest(ar or [], en or []) if (t := text(a, e))]


class CityForm(BaseModel):
    name_ar: str | None = None
    name_en: str | None = None
    region_ar: str | None = None
    region_en: str | None = None
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)

    def to_in(self) -> CityIn:
        return CityIn(name=required(self.name_ar, self.name_en), region=text(self.region_ar, self.region_en), location=GeoPoint(lat=self.lat, lng=self.lng))


class PlaceForm(BaseModel):
    name_ar: str | None = None
    name_en: str | None = None
    description_ar: str | None = None
    description_en: str | None = None
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    city_id: str
    nearby_site_ids: list[str] = []
    nearby_guesthouse_ids: list[str] = []
    photo_urls: list[str] = []

    def fields(self) -> dict:
        return dict(name=required(self.name_ar, self.name_en), description=required(self.description_ar, self.description_en),
                    location=GeoPoint(lat=self.lat, lng=self.lng), city_id=self.city_id, nearby_site_ids=self.nearby_site_ids,
                    nearby_guesthouse_ids=self.nearby_guesthouse_ids, photos=photos(self.photo_urls))


class SiteForm(PlaceForm):
    def to_in(self) -> SiteIn:
        return SiteIn(**self.fields())


class GuestHouseForm(PlaceForm):
    services_ar: list[str] = []
    services_en: list[str] = []

    def to_in(self) -> GuestHouseIn:
        return GuestHouseIn(**self.fields(), services=texts(self.services_ar, self.services_en))


class RoomTypeForm(BaseModel):
    id: str | None = Field(default=None, description="Leave empty to generate one")
    name_ar: str | None = None
    name_en: str | None = None
    persons_per_room: int = Field(ge=1)
    rooms_total: int = Field(ge=1)
    price_per_night: int = Field(ge=0)
    photo_urls: list[str] = []

    def to_in(self, id: str) -> RoomType:
        return RoomType(id=id, name=required(self.name_ar, self.name_en), persons_per_room=self.persons_per_room,
                        rooms_total=self.rooms_total, price_per_night=self.price_per_night, photos=photos(self.photo_urls))


class ContactForm(BaseModel):
    line_name: str
    contact_method: str = Field(description="e.g. phone, whatsapp, email")
    contact_address: str

    def to_in(self) -> Contact:
        return Contact(**self.model_dump())


class TourForm(BaseModel):
    title_ar: str | None = None
    title_en: str | None = None
    description_ar: str | None = None
    description_en: str | None = None
    site_ids: list[str] = Field(min_length=1)
    starts_at: datetime
    ends_at: datetime
    capacity: int = Field(ge=1)
    price_per_person: int = Field(ge=0)
    photo_urls: list[str] = []

    def to_in(self) -> TourIn:
        return TourIn(title=required(self.title_ar, self.title_en), description=required(self.description_ar, self.description_en),
                      site_ids=self.site_ids, starts_at=self.starts_at, ends_at=self.ends_at, capacity=self.capacity,
                      price_per_person=self.price_per_person, photos=photos(self.photo_urls))


class BookingForm(BaseModel):
    listing_type: BookableType
    listing_id: str
    units: int = Field(ge=1, description="Tour: number of people. Guesthouse: number of rooms.")
    room_type_id: str | None = Field(default=None, description="Guesthouse only")
    guests: int | None = Field(default=None, ge=1, description="Guesthouse only; defaults to a full room")
    arrival: datetime | None = Field(default=None, description="Guesthouse only")
    departure: datetime | None = Field(default=None, description="Guesthouse only")

    def to_in(self) -> BookingIn:
        return BookingIn(**self.model_dump())


class ReviewForm(BaseModel):
    booking_id: str
    target_type: ReviewTarget
    target_id: str
    rating: int = Field(ge=1, le=5)
    text: str = Field(min_length=3, max_length=4000, description="Its sentiment is deduced from this text")
    lang: Literal["ar", "en"] = "ar"

    def to_in(self) -> ReviewIn:
        return ReviewIn(**self.model_dump())


class ReviewPatchForm(BaseModel):
    rating: int | None = Field(default=None, ge=1, le=5)
    text: str | None = Field(default=None, min_length=3, max_length=4000)

    def to_in(self) -> ReviewPatch:
        return ReviewPatch(**self.model_dump(exclude_none=True))


class AccountForm(BaseModel):
    name_ar: str | None = None
    name_en: str | None = None
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    languages: list[str] = ["ar"]


class StaffForm(AccountForm):
    """Desk, analysts and admins have nothing more than a name and an email."""

    def to_in(self, role: Role) -> AccountIn:
        return AccountIn(role=role, name=required(self.name_ar, self.name_en), email=self.email, languages=self.languages)


class VisitorForm(AccountForm):
    interests: list[str] = []

    def to_in(self) -> AccountIn:
        return AccountIn(role=Role.VISITOR, name=required(self.name_ar, self.name_en), email=self.email, languages=self.languages,
                         interests=self.interests)


class GuideForm(AccountForm):
    bio_ar: str | None = None
    bio_en: str | None = None
    expertise_site_ids: list[str] = []
    services_ar: list[str] = []
    services_en: list[str] = []
    photo_urls: list[str] = []

    def to_in(self) -> AccountIn:
        return AccountIn(role=Role.GUIDE, name=required(self.name_ar, self.name_en), email=self.email, languages=self.languages,
                         bio=text(self.bio_ar, self.bio_en), expertise_site_ids=self.expertise_site_ids,
                         services=texts(self.services_ar, self.services_en), photos=photos(self.photo_urls))


class ProfileForm(BaseModel):
    """Edit your own profile: send only what changes. Which fields apply depends on your account type."""
    name_ar: str | None = None
    name_en: str | None = None
    bio_ar: str | None = None
    bio_en: str | None = None
    languages: list[str] | None = None
    interests: list[str] | None = None
    expertise_site_ids: list[str] | None = None
    services_ar: list[str] | None = None
    services_en: list[str] | None = None
    photo_urls: list[str] | None = None

    def to_in(self) -> AccountPatch:
        patch = AccountPatch(languages=self.languages, interests=self.interests, expertise_site_ids=self.expertise_site_ids,
                             name=text(self.name_ar, self.name_en), bio=text(self.bio_ar, self.bio_en))
        if self.services_ar is not None or self.services_en is not None:
            patch.services = texts(self.services_ar, self.services_en)
        if self.photo_urls is not None:
            patch.photos = photos(self.photo_urls)
        return patch


CityFormData = Annotated[CityForm, Form()]
SiteFormData = Annotated[SiteForm, Form()]
GuestHouseFormData = Annotated[GuestHouseForm, Form()]
RoomTypeFormData = Annotated[RoomTypeForm, Form()]
ContactFormData = Annotated[ContactForm, Form()]
TourFormData = Annotated[TourForm, Form()]
BookingFormData = Annotated[BookingForm, Form()]
ReviewFormData = Annotated[ReviewForm, Form()]
ReviewPatchFormData = Annotated[ReviewPatchForm, Form()]
StaffFormData = Annotated[StaffForm, Form()]
VisitorFormData = Annotated[VisitorForm, Form()]
GuideFormData = Annotated[GuideForm, Form()]
ProfileFormData = Annotated[ProfileForm, Form()]
