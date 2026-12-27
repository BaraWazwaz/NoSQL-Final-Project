"""Free nights of a room are stored and shown as inclusive ranges (a year of free nights is one range, not 365 dates)."""

from collections.abc import Iterable
from datetime import datetime, timedelta

from pydantic import BaseModel, Field


class DateRange(BaseModel):
    start: datetime = Field(description="First free night (UTC midnight)")
    end: datetime = Field(description="Last free night, inclusive")


def to_ranges(nights: Iterable[datetime]) -> list[DateRange]:
    """Packs nights into the fewest inclusive ranges, earliest first."""
    ranges: list[DateRange] = []
    for night in sorted(set(nights)):
        if ranges and night - ranges[-1].end == timedelta(days=1):
            ranges[-1].end = night
        else:
            ranges.append(DateRange(start=night, end=night))
    return ranges


def to_nights(ranges: Iterable[DateRange]) -> set[datetime]:
    """Every night inside the ranges."""
    return {r.start + timedelta(days=i) for r in ranges for i in range((r.end - r.start).days + 1)}
