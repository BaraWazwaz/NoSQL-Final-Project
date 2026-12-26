"""Forms for creating and editing accounts."""

from __future__ import annotations

from typing import Annotated
from fastapi import Form
from pydantic import Field

from ...models.common import PhotoMeta
from ...models.entities import Admin, Analyst, Desk, Guide, Visitor
from ...models.inputs import ProfilePatch
from .fields import Bilingual, EMAIL, Ids, Url, required, text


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
    interests: Annotated[
        list[Annotated[str, Field(min_length=1, max_length=40, examples=["history"])]], Field(max_length=20)
    ] = []

    def to_account(self) -> Visitor:
        return Visitor(
            id="",
            name=required(self.name_ar, self.name_en),
            email=self.email,
            bio=text(self.bio_ar, self.bio_en),
            pfp=PhotoMeta(url=self.pfp_url) if self.pfp_url else None,
            interests=self.interests,
        )


class GuideForm(ProfileFields):
    expertise_site_ids: Ids = []

    def to_account(self) -> Guide:
        return Guide(
            id="",
            name=required(self.name_ar, self.name_en),
            email=self.email,
            bio=text(self.bio_ar, self.bio_en),
            pfp=PhotoMeta(url=self.pfp_url) if self.pfp_url else None,
        )


class ProfileForm(Bilingual):
    """Edit your own profile: send only what changes. Which fields apply depends on your account type."""

    bio_ar: Annotated[str | None, Field(max_length=2000)] = None
    bio_en: Annotated[str | None, Field(max_length=2000)] = None
    pfp_url: Url | None = None
    interests: Annotated[list[Annotated[str, Field(min_length=1, max_length=40)]] | None, Field(max_length=20)] = None
    expertise_site_ids: Ids | None = None

    def to_in(self) -> ProfilePatch:
        return ProfilePatch(
            name=text(self.name_ar, self.name_en),
            bio=text(self.bio_ar, self.bio_en),
            pfp=PhotoMeta(url=self.pfp_url) if self.pfp_url else None,
            interests=self.interests,
            expertise_site_ids=self.expertise_site_ids,
        )


VisitorFormData = Annotated[VisitorForm, Form()]


GuideFormData = Annotated[GuideForm, Form()]


StaffFormData = Annotated[StaffForm, Form()]


ProfileFormData = Annotated[ProfileForm, Form()]
