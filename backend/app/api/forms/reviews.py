"""Forms for writing and editing a review."""

from __future__ import annotations

from typing import Annotated, Literal
from fastapi import Form
from pydantic import BaseModel, Field

from ...models.enums import ReviewTarget
from ...models.inputs import ReviewIn
from .fields import Id


class ReviewForm(BaseModel):
    booking_id: Id
    target_type: ReviewTarget
    target_id: Id
    rating: Annotated[int, Field(ge=1, le=5)]
    text: Annotated[
        str,
        Field(
            min_length=3,
            max_length=4000,
            examples=["A wonderful tour, the guide knew every story."],
            description="Its sentiment is deduced from this text",
        ),
    ]
    lang: Literal["ar", "en"] = "ar"

    def to_in(self) -> ReviewIn:
        return ReviewIn(**self.model_dump())


class ReviewPatchForm(BaseModel):
    rating: Annotated[int | None, Field(ge=1, le=5)] = None
    text: Annotated[str | None, Field(min_length=3, max_length=4000)] = None


ReviewFormData = Annotated[ReviewForm, Form()]


ReviewPatchFormData = Annotated[ReviewPatchForm, Form()]
