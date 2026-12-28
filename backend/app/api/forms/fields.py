"""The formats every form field is checked against, and what all forms share."""

from __future__ import annotations

from typing import Annotated
from pydantic import BaseModel, Field

from ...errors import Invalid
from ...models.common import LocalizedText, PhotoMeta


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
