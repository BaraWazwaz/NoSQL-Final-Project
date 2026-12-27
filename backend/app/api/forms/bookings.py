"""The query parameters of a booking."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated
from pydantic import BaseModel, Field


class StayQuery(BaseModel):
    """Query parameters of POST /guesthouses/{id}/rooms/{room_id}/bookings: the dates and hours of the stay."""

    arrival: Annotated[datetime, Field(description="Date and hour", examples=["2027-02-01T14:00:00Z"])]
    departure: Annotated[datetime, Field(description="A later date than arrival", examples=["2027-02-03T11:00:00Z"])]
