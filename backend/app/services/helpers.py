"""Small functions the services share: ids, roles, pages, tours and nights."""

from __future__ import annotations

import uuid
from datetime import date, datetime, time, timedelta, timezone

from ..errors import NotFound
from ..models.common import Page
from ..models.entities import Account, Tour
from ..models.enums import Role
from ..repositories.abstract import Repositories


def new_entity_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


def actor_has_role(actor: Account | None, role: Role) -> bool:
    """ADMIN holds every DESK and ANALYST power."""
    return actor is not None and (
        actor.role == role or (actor.role == Role.ADMIN and role in (Role.DESK, Role.ANALYST))
    )


def paged(fetch, limit: int, offset: int) -> Page:
    """`fetch(limit, offset)` is a repository call. Ask for one extra row to know whether another page exists."""
    rows = fetch(limit + 1, offset)
    return Page(
        items=rows[:limit], limit=limit, offset=offset, next_offset=offset + limit if len(rows) > limit else None
    )


def get_tour_or_raise(r: Repositories, id: str) -> Tour:
    if (tour := r.tours.get(id)) is None:
        raise NotFound(f"Tour '{id}' not found")
    return tour


def nights_of_stay(arrival: datetime, departure: datetime) -> list[datetime]:
    """The nights a stay uses: the UTC date of each day from arrival up to the day before departure."""
    first, last = arrival.astimezone(timezone.utc).date(), departure.astimezone(timezone.utc).date()
    return [datetime.combine(first + timedelta(days=i), time(), timezone.utc) for i in range((last - first).days)]


def nights_between(first: date, last: date) -> list[datetime]:
    """Both ends included."""
    return [datetime.combine(first + timedelta(days=i), time(), timezone.utc) for i in range((last - first).days + 1)]
