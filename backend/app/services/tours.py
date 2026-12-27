from __future__ import annotations

from collections.abc import Collection
from typing import cast
from datetime import datetime

from ..tracing import traced
from ..errors import Conflict, Forbidden, Invalid
from ..models.entities import Account, Guide, Tour, TourDetails, VisitorRef
from ..models.enums import TourStatus
from ..models.inputs import TourIn
from ..models.summaries import TourRef
from .context import ServiceContext
from .helpers import actor_has_role, get_tour_or_raise, new_entity_id
from .bookings import BookingService
from .references import seats_left, tour_ref, References, guide_ref, site_ref
from ..models.enums import Role


@traced
class TourService:
    def __init__(self, context: ServiceContext, references: References, bookings: BookingService):
        self.context, self.repositories, self.references, self.bookings = (
            context,
            context.repositories,
            references,
            bookings,
        )

    def get(self, id: str) -> Tour:
        self.bookings.expire_due()
        return get_tour_or_raise(self.repositories, id)

    def details(self, id: str, actor: Account) -> TourDetails:
        """The public page of a tour. The holders of the seats are not in it (see `participants`)."""
        t = self.get(id)
        return TourDetails(
            **t.model_dump(exclude={"participants", "referenced_at"}),
            seats_taken=len(t.participants),
            seats_left=seats_left(t),
            booked=any(p.id == actor.id for p in t.participants),
        )

    def record(self, id: str, actor: Account) -> Tour:
        """The tour as stored, with its participants: for its guide and the staff."""
        return self._own(id, actor, desk_ok=True)

    def participants(self, id: str, actor: Account) -> list[VisitorRef]:
        """Who holds a seat: for the tour's guide and the staff only."""
        return self._own(id, actor, desk_ok=True).participants

    def _sites(self, site_ids: list[str]):
        found = {s.id: s for s in self.repositories.sites.get_many_by_ids(list(dict.fromkeys(site_ids)))}
        if len(found) != len(set(site_ids)):
            raise Invalid("Unknown site in site_ids")
        return [site_ref(found[i]) for i in dict.fromkeys(site_ids)]

    def _check(self, data: TourIn) -> None:
        if data.ends_at <= data.starts_at:
            raise Invalid("ends_at must be after starts_at")

    def create(self, data: TourIn, guide: Account) -> Tour:
        if not isinstance(guide, Guide):
            raise Forbidden("Only guides create tours")
        self._check(data)
        if data.starts_at <= self.context.now():
            raise Invalid("A tour must start in the future")
        tour = Tour(
            id=new_entity_id("tour"),
            **data.model_dump(exclude={"site_ids"}),
            guide=guide_ref(guide),
            sites=self._sites(data.site_ids),
        )
        self.repositories.tours.insert_or_replace(tour)
        self.references.register("tours", tour)
        self.context.forget_cached_site_pages(*(s.id for s in tour.sites))
        return tour

    def _own(self, id: str, actor: Account, *, desk_ok: bool = False) -> Tour:
        t = self.get(id)
        if not (t.guide.id == actor.id or (desk_ok and actor_has_role(actor, Role.DESK))):
            raise Forbidden("Only the tour's guide can do this")
        return t

    def update(self, id: str, data: TourIn, actor: Account) -> Tour:
        t = self._own(id, actor)
        self._check(data)
        sites = self._sites(data.site_ids)

        def change(stored: Tour) -> Tour:
            if stored.status != TourStatus.SCHEDULED:
                raise Conflict(f"A {stored.status} tour cannot be edited")
            if stored.participants and (data.starts_at != stored.starts_at or data.ends_at != stored.ends_at):
                raise Conflict("Cannot move a tour that already has bookings; cancel it and create another")
            if data.capacity < len(stored.participants):
                raise Conflict(f"Capacity cannot go below the {len(stored.participants)} seats already taken")
            return Tour(
                id=id,
                **data.model_dump(exclude={"site_ids"}),
                guide=stored.guide,
                sites=sites,
                participants=stored.participants,
                status=stored.status,
                referenced_at=stored.referenced_at,
            )

        updated = cast(Tour, self.repositories.tours.update_atomically(id, change))
        self.references.register("tours", updated)
        self.references.propagate("tours", updated)
        self.context.forget_cached_site_pages(*(s.id for s in t.sites), *(s.id for s in updated.sites))
        return updated

    def _move(
        self, id: str, actor: Account, allowed: Collection[TourStatus], to: TourStatus, *, desk_ok: bool = False
    ) -> Tour:
        t = self._own(id, actor, desk_ok=desk_ok)

        def change(stored: Tour) -> Tour:
            if stored.status not in allowed:
                raise Conflict(f"A {stored.status} tour cannot become {to}")
            stored.status = to
            return stored

        moved = cast(Tour, self.repositories.tours.update_atomically(id, change))
        self.context.forget_cached_site_pages(*(s.id for s in t.sites))
        return moved

    def start(self, id: str, actor: Account) -> Tour:
        """After registering the present visitors (POST /bookings/{id}/attend)."""
        return self._move(id, actor, (TourStatus.SCHEDULED,), TourStatus.RUNNING)

    def complete(self, id: str, actor: Account) -> Tour:
        return self._move(id, actor, (TourStatus.RUNNING,), TourStatus.COMPLETED)

    def cancel(self, id: str, actor: Account) -> tuple[Tour, int]:
        """The guide (or the desk) aborts a SCHEDULED or RUNNING tour: every booking is refunded in full."""
        self._move(id, actor, (TourStatus.SCHEDULED, TourStatus.RUNNING), TourStatus.CANCELLED, desk_ok=True)
        count = self.bookings.cancel_all_for_tour(id)
        return get_tour_or_raise(self.repositories, id), count

    def list_tours(
        self, site_id: str | None, status: TourStatus | None, from_date: datetime | None, to_date: datetime | None
    ) -> list[TourRef]:
        """Soonest first. One of site and status at a time (the database keeps one index per combination); from_date and
        to_date bound the start."""
        if site_id is not None and status is not None:
            raise Invalid("Filter tours by site_id or by status, not both")
        self.bookings.expire_due()  # expired holds give their seats back first
        tours = self.repositories.tours.list_tours(site_id, status, from_date, to_date)
        return [tour_ref(t) for t in tours]
