"""Request bodies as flat form fields, so /docs shows one box per field, with the format rules checked on the way in.

Bilingual texts are two fields (`name_ar`, `name_en`; one is enough) and lists are repeated fields.
`to_in()` turns a form into what the services take."""
from __future__ import annotations

import re
from datetime import date, datetime
from typing import Annotated, Literal

from fastapi import Form
from pydantic import BaseModel, Field, model_validator

from ..errors import Invalid
from ..models.common import GeoPoint, LocalizedText, PhotoMeta
from ..models.entities import Admin, Analyst, Contact, Desk, Guide, Visitor
from ..models.enums import BookableType, ContactMethod, ReviewTarget
from ..models.inputs import BookingRequest, GuestHouseIn, PlaceIn, ProfilePatch, ReviewIn, RoomIn, TourIn

EMAIL = r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$"
PHONE = r"^\+?[0-9][0-9 ()-]{5,19}$"
URL = r"^(https?://\S+|/media/\S+)$"
ID = r"^[A-Za-z0-9_-]{1,64}$"

Id = Annotated[str, Field(pattern=ID, examples=["site_1a2b3c4d5e6f"])]
Short = Annotated[str, Field(min_length=1, max_length=120)]
Long = Annotated[str, Field(min_length=1, max_length=4000)]
Lat = Annotated[float, Field(ge=-90, le=90, examples=[31.7054])]
Lng = Annotated[float, Field(ge=-180, le=180, examples=[35.2024])]
Url = Annotated[str, Field(pattern=URL, max_length=500, examples=["/media/3f2a9c.jpg"])]
Urls = Annotated[list[Url], Field(max_length=20)]
Ids = Annotated[list[Id], Field(max_length=50)]


def text(ar: str | None, en: str | None) -> LocalizedText | None:
    return LocalizedText(ar=ar or None, en=en or None) if (ar or en) else None


def required(ar: str | None, en: str | None) -> LocalizedText:
    if (t := text(ar, en)) is None:
        raise Invalid("Give the text in Arabic, English or both")
    return t


def photos(urls: list[str] | None) -> list[PhotoMeta]:
    return [PhotoMeta(url=u) for u in urls or []]


class Bilingual(BaseModel):
    """Used by forms with a `name` (name_ar, name_en)."""
    name_ar: Annotated[str | None, Field(max_length=120, examples=["كنيسة المهد"])] = None
    name_en: Annotated[str | None, Field(max_length=120, examples=["Church of the Nativity"])] = None


# ---------------------------------------------------------------- accounts
class AccountForm(Bilingual):
    name_en: Annotated[str | None, Field(max_length=120, examples=["Layla Masri"])] = None
    name_ar: Annotated[str | None, Field(max_length=120, examples=["ليلى مصري"])] = None
    email: Annotated[str, Field(pattern=EMAIL, max_length=120, examples=["layla.masri@example.com"])]


class StaffForm(AccountForm):
    """Desk, analysts and admins have only a name and an email."""

    def desk(self) -> Desk:
        return Desk(id="", name=required(self.name_ar, self.name_en), email=self.email)

    def analyst(self) -> Analyst:
        return Analyst(id="", name=required(self.name_ar, self.name_en), email=self.email)

    def admin(self) -> Admin:
        return Admin(id="", name=required(self.name_ar, self.name_en), email=self.email)


class ProfileFields(AccountForm):
    bio_ar: Annotated[str | None, Field(max_length=2000)] = None
    bio_en: Annotated[str | None, Field(max_length=2000, examples=["Licensed guide, 10 years in Bethlehem."])] = None
    pfp_url: Url | None = None


class VisitorForm(ProfileFields):
    interests: Annotated[list[Annotated[str, Field(min_length=1, max_length=40, examples=["history"])]], Field(max_length=20)] = []

    def to_account(self) -> Visitor:
        return Visitor(id="", name=required(self.name_ar, self.name_en), email=self.email, bio=text(self.bio_ar, self.bio_en),
                       pfp=PhotoMeta(url=self.pfp_url) if self.pfp_url else None, interests=self.interests)


class GuideForm(ProfileFields):
    expertise_site_ids: Ids = []

    def to_account(self) -> Guide:
        return Guide(id="", name=required(self.name_ar, self.name_en), email=self.email, bio=text(self.bio_ar, self.bio_en),
                     pfp=PhotoMeta(url=self.pfp_url) if self.pfp_url else None)


class ProfileForm(Bilingual):
    """Edit your own profile: send only what changes. Which fields apply depends on your account type."""
    bio_ar: Annotated[str | None, Field(max_length=2000)] = None
    bio_en: Annotated[str | None, Field(max_length=2000)] = None
    pfp_url: Url | None = None
    interests: Annotated[list[Annotated[str, Field(min_length=1, max_length=40)]] | None, Field(max_length=20)] = None
    expertise_site_ids: Ids | None = None

    def to_in(self) -> ProfilePatch:
        return ProfilePatch(name=text(self.name_ar, self.name_en), bio=text(self.bio_ar, self.bio_en),
                            pfp=PhotoMeta(url=self.pfp_url) if self.pfp_url else None, interests=self.interests,
                            expertise_site_ids=self.expertise_site_ids)


# ---------------------------------------------------------------- sites and guesthouses
class SiteForm(Bilingual):
    description_ar: Annotated[str | None, Field(max_length=4000)] = None
    description_en: Annotated[str | None, Field(max_length=4000, examples=["One of the oldest working churches in the world."])] = None
    lat: Lat
    lng: Lng
    city: Annotated[str, Field(min_length=1, max_length=80, examples=["Bethlehem"])]
    nearby_site_ids: Ids = []
    nearby_guesthouse_ids: Ids = []
    photo_urls: Urls = []

    def fields(self) -> dict:
        return dict(name=required(self.name_ar, self.name_en), description=required(self.description_ar, self.description_en),
                    location=GeoPoint(lat=self.lat, lng=self.lng), city=self.city, nearby_site_ids=self.nearby_site_ids,
                    nearby_guesthouse_ids=self.nearby_guesthouse_ids, photos=photos(self.photo_urls))

    def to_in(self) -> PlaceIn:
        return PlaceIn(**self.fields())


class GuestHouseForm(SiteForm):
    services_ar: Annotated[list[Annotated[str, Field(min_length=1, max_length=80)]], Field(max_length=30)] = []
    services_en: Annotated[list[Annotated[str, Field(min_length=1, max_length=80, examples=["Breakfast"])]], Field(max_length=30)] = []

    def to_in(self) -> GuestHouseIn:  # type: ignore[override]
        from itertools import zip_longest
        services = [t for a, e in zip_longest(self.services_ar, self.services_en) if (t := text(a, e))]  # matched by position
        return GuestHouseIn(**self.fields(), services=services)


class RoomForm(Bilingual):
    name_en: Annotated[str | None, Field(max_length=120, examples=["Olive Room"])] = None
    description_ar: Annotated[str | None, Field(max_length=2000)] = None
    description_en: Annotated[str | None, Field(max_length=2000, examples=["Double bed, garden view"])] = None
    persons_per_room: Annotated[int, Field(ge=1, le=20, examples=[2])]
    price_per_night: Annotated[int, Field(ge=0, le=100000, examples=[280], description="ILS")]
    photo_urls: Urls = []
    available_from: Annotated[date, Field(examples=["2027-01-01"])]
    available_to: Annotated[date, Field(examples=["2027-06-30"], description="Last free night, inclusive")]

    def to_in(self) -> RoomIn:
        return RoomIn(name=required(self.name_ar, self.name_en), description=required(self.description_ar, self.description_en),
                      persons_per_room=self.persons_per_room, price_per_night=self.price_per_night, photos=photos(self.photo_urls),
                      available_from=self.available_from, available_to=self.available_to)


class ContactForm(BaseModel):
    line_name_ar: Annotated[str | None, Field(max_length=80)] = None
    line_name_en: Annotated[str | None, Field(max_length=80, examples=["Reception"])] = None
    contact_method: ContactMethod
    contact_address: Annotated[str, Field(min_length=3, max_length=200, examples=["+970 2 274 0000"])]

    @model_validator(mode="after")
    def address_fits_method(self):
        rule = {ContactMethod.EMAIL: EMAIL, ContactMethod.PHONE: PHONE, ContactMethod.WHATSAPP: PHONE}.get(self.contact_method, r"^https?://\S+$")
        if not re.match(rule, self.contact_address):
            raise ValueError(f"contact_address is not a valid {self.contact_method.lower()} address")
        return self

    def to_in(self) -> Contact:
        return Contact(line_name=required(self.line_name_ar, self.line_name_en), contact_method=self.contact_method, contact_address=self.contact_address)


# ---------------------------------------------------------------- tours, bookings, reviews
class TourForm(BaseModel):
    title_ar: Annotated[str | None, Field(max_length=120)] = None
    title_en: Annotated[str | None, Field(max_length=120, examples=["Bethlehem and Herodion"])] = None
    description_ar: Annotated[str | None, Field(max_length=4000)] = None
    description_en: Annotated[str | None, Field(max_length=4000, examples=["The Nativity church, then Herod's hilltop fortress."])] = None
    site_ids: Annotated[list[Id], Field(min_length=1, max_length=10)]
    starts_at: Annotated[datetime, Field(examples=["2027-01-15T09:00:00Z"])]
    ends_at: Annotated[datetime, Field(examples=["2027-01-15T14:00:00Z"])]
    capacity: Annotated[int, Field(ge=1, le=500, examples=[12])]
    price_per_person: Annotated[int, Field(ge=0, le=100000, examples=[150], description="ILS")]
    photo_urls: Urls = []

    def to_in(self) -> TourIn:
        return TourIn(title=required(self.title_ar, self.title_en), description=required(self.description_ar, self.description_en),
                      site_ids=self.site_ids, starts_at=self.starts_at, ends_at=self.ends_at, capacity=self.capacity,
                      price_per_person=self.price_per_person, photos=photos(self.photo_urls))


class BookingQuery(BaseModel):
    """Query parameters of POST /bookings: a tour needs `listing_type` and `listing_id`; a guesthouse stay also a room and dates."""
    listing_type: BookableType
    listing_id: Id
    room_id: Annotated[str | None, Field(pattern=ID, description="Guesthouse only", examples=["room_1a2b3c4d5e6f"])] = None
    arrival: Annotated[datetime | None, Field(description="Guesthouse only; date and hour", examples=["2027-02-01T14:00:00Z"])] = None
    departure: Annotated[datetime | None, Field(description="Guesthouse only; a later date than arrival", examples=["2027-02-03T11:00:00Z"])] = None

    def to_in(self) -> BookingRequest:
        return BookingRequest(**self.model_dump())


class ReviewForm(BaseModel):
    booking_id: Id
    target_type: ReviewTarget
    target_id: Id
    rating: Annotated[int, Field(ge=1, le=5)]
    text: Annotated[str, Field(min_length=3, max_length=4000, examples=["A wonderful tour, the guide knew every story."], description="Its sentiment is deduced from this text")]
    lang: Literal["ar", "en"] = "ar"

    def to_in(self) -> ReviewIn:
        return ReviewIn(**self.model_dump())


class ReviewPatchForm(BaseModel):
    rating: Annotated[int | None, Field(ge=1, le=5)] = None
    text: Annotated[str | None, Field(min_length=3, max_length=4000)] = None


VisitorFormData = Annotated[VisitorForm, Form()]
GuideFormData = Annotated[GuideForm, Form()]
StaffFormData = Annotated[StaffForm, Form()]
ProfileFormData = Annotated[ProfileForm, Form()]
SiteFormData = Annotated[SiteForm, Form()]
GuestHouseFormData = Annotated[GuestHouseForm, Form()]
RoomFormData = Annotated[RoomForm, Form()]
ContactFormData = Annotated[ContactForm, Form()]
TourFormData = Annotated[TourForm, Form()]
ReviewFormData = Annotated[ReviewForm, Form()]
ReviewPatchFormData = Annotated[ReviewPatchForm, Form()]
