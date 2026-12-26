"""The query parameters of a booking."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated
from pydantic import BaseModel, Field

from ...models.enums import BookableType
from ...models.inputs import BookingRequest
from .fields import ID, Id


class BookingQuery(BaseModel):
    """Query parameters of POST /bookings: a tour needs `listing_type` and `listing_id`; a guesthouse stay also a room and dates."""

    listing_type: BookableType
    listing_id: Id
    room_id: Annotated[str | None, Field(pattern=ID, description="Guesthouse only", examples=["room_1a2b3c4d5e6f"])] = (
        None
    )
    arrival: Annotated[
        datetime | None, Field(description="Guesthouse only; date and hour", examples=["2027-02-01T14:00:00Z"])
    ] = None
    departure: Annotated[
        datetime | None,
        Field(description="Guesthouse only; a later date than arrival", examples=["2027-02-03T11:00:00Z"]),
    ] = None

    def to_in(self) -> BookingRequest:
        return BookingRequest(**self.model_dump())
