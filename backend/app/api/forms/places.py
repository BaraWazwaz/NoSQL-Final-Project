"""Forms for sites, guesthouses, rooms and contacts."""

from __future__ import annotations

import re
from datetime import date
from typing import Annotated
from fastapi import Form
from pydantic import BaseModel, Field, model_validator

from ...models.common import GeoPoint
from ...models.entities import Contact
from ...models.enums import ContactMethod
from ...models.inputs import GuestHouseIn, PlaceIn, RoomIn
from .fields import Bilingual, EMAIL, Ids, Lat, Lng, PHONE, Urls, photos, required, text


# ---------------------------------------------------------------- sites and guesthouses
class SiteForm(Bilingual):
    description_ar: Annotated[str | None, Field(max_length=4000)] = None
    description_en: Annotated[
        str | None, Field(max_length=4000, examples=["One of the oldest working churches in the world."])
    ] = None
    lat: Lat
    lng: Lng
    city: Annotated[str, Field(min_length=1, max_length=80, examples=["Bethlehem"])]
    nearby_site_ids: Ids = []
    nearby_guesthouse_ids: Ids = []
    photo_urls: Urls = []

    def fields(self) -> dict:
        return dict(
            name=required(self.name_ar, self.name_en),
            description=required(self.description_ar, self.description_en),
            location=GeoPoint(lat=self.lat, lng=self.lng),
            city=self.city,
            nearby_site_ids=self.nearby_site_ids,
            nearby_guesthouse_ids=self.nearby_guesthouse_ids,
            photos=photos(self.photo_urls),
        )

    def to_in(self) -> PlaceIn:
        return PlaceIn(**self.fields())


class GuestHouseForm(SiteForm):
    services_ar: Annotated[list[Annotated[str, Field(min_length=1, max_length=80)]], Field(max_length=30)] = []
    services_en: Annotated[
        list[Annotated[str, Field(min_length=1, max_length=80, examples=["Breakfast"])]], Field(max_length=30)
    ] = []

    def to_in(self) -> GuestHouseIn:  # type: ignore[override]
        from itertools import zip_longest

        services = [
            t for a, e in zip_longest(self.services_ar, self.services_en) if (t := text(a, e))
        ]  # matched by position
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
        return RoomIn(
            name=required(self.name_ar, self.name_en),
            description=required(self.description_ar, self.description_en),
            persons_per_room=self.persons_per_room,
            price_per_night=self.price_per_night,
            photos=photos(self.photo_urls),
            available_from=self.available_from,
            available_to=self.available_to,
        )


class ContactForm(BaseModel):
    line_name_ar: Annotated[str | None, Field(max_length=80)] = None
    line_name_en: Annotated[str | None, Field(max_length=80, examples=["Reception"])] = None
    contact_method: ContactMethod
    contact_address: Annotated[str, Field(min_length=3, max_length=200, examples=["+970 2 274 0000"])]

    @model_validator(mode="after")
    def address_fits_method(self):
        rule = {ContactMethod.EMAIL: EMAIL, ContactMethod.PHONE: PHONE, ContactMethod.WHATSAPP: PHONE}.get(
            self.contact_method, r"^https?://\S+$"
        )
        if not re.match(rule, self.contact_address):
            raise ValueError(f"contact_address is not a valid {self.contact_method.lower()} address")
        return self

    def to_in(self) -> Contact:
        return Contact(
            line_name=required(self.line_name_ar, self.line_name_en),
            contact_method=self.contact_method,
            contact_address=self.contact_address,
        )


SiteFormData = Annotated[SiteForm, Form()]


GuestHouseFormData = Annotated[GuestHouseForm, Form()]


RoomFormData = Annotated[RoomForm, Form()]


ContactFormData = Annotated[ContactForm, Form()]
