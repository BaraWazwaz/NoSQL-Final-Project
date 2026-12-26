from __future__ import annotations

from collections.abc import Collection
from datetime import datetime

from ..tracing import traced
from ..errors import Conflict, Forbidden, Invalid
from ..models.entities import Account, Guide, Tour, TourView
from ..models.enums import TourStatus
from ..models.inputs import TourIn
from .context import ServiceContext
from .helpers import actor_has_role, get_tour_or_raise, new_entity_id
from .bookings import BookingService
from .references import References, guide_ref, site_ref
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

    def view(self, t: Tour) -> TourView:
        return TourView(
            **t.model_dump(),
            seats_left=max(t.capacity - len(t.participants), 0) if t.status == TourStatus.SCHEDULED else 0,
        )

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
        if t.status != TourStatus.SCHEDULED:
            raise Conflict(f"A {t.status} tour cannot be edited")
        if t.participants and (data.starts_at != t.starts_at or data.ends_at != t.ends_at):
            raise Conflict("Cannot move a tour that already has bookings; cancel it and create another")
        if data.capacity < len(t.participants):
            raise Conflict(f"Capacity cannot go below the {len(t.participants)} seats already taken")
        updated = Tour(
            id=id,
            **data.model_dump(exclude={"site_ids"}),
            guide=t.guide,
            sites=self._sites(data.site_ids),
            participants=t.participants,
            status=t.status,
            referenced_at=t.referenced_at,
        )
        self.repositories.tours.insert_or_replace(updated)
        self.references.register("tours", updated)
        self.references.propagate("tours", updated)
        self.context.forget_cached_site_pages(*(s.id for s in t.sites), *(s.id for s in updated.sites))
        return updated

    def _move(self, id: str, actor: Account, allowed: Collection[TourStatus], to: TourStatus) -> Tour:
        t = self._own(id, actor)
        if t.status not in allowed:
            raise Conflict(f"A {t.status} tour cannot become {to}")
        t.status = to
        self.repositories.tours.insert_or_replace(t)
        self.context.forget_cached_site_pages(*(s.id for s in t.sites))
        return t

    def start(self, id: str, actor: Account) -> Tour:
        """After registering the present visitors (POST /bookings/{id}/attend)."""
        return self._move(id, actor, (TourStatus.SCHEDULED,), TourStatus.RUNNING)

    def complete(self, id: str, actor: Account) -> Tour:
        return self._move(id, actor, (TourStatus.RUNNING,), TourStatus.COMPLETED)

    def cancel(self, id: str, actor: Account) -> tuple[Tour, int]:
        """The guide (or the desk) aborts a SCHEDULED or RUNNING tour: every booking is refunded in full."""
        t = self._own(id, actor, desk_ok=True)
        if t.status not in (TourStatus.SCHEDULED, TourStatus.RUNNING):
            raise Conflict(f"A {t.status} tour cannot be cancelled")
        t.status = TourStatus.CANCELLED
        self.repositories.tours.insert_or_replace(t)
        count = self.bookings.cancel_all_for_tour(id)
        self.context.forget_cached_site_pages(*(s.id for s in t.sites))
        return get_tour_or_raise(self.repositories, id), count

    def list_tours(
        self, site_id: str | None, guide_id: str | None, status: TourStatus | None, starting_after: datetime | None
    ) -> list[Tour]:
        """Soonest first. One of site, guide and status at a time (the database keeps one index per combination)."""
        if sum(f is not None for f in (site_id, guide_id, status)) > 1:
            raise Invalid("Filter tours by one of site_id, guide_id and status at a time")
        self.bookings.expire_due()  # expired holds give their seats back first
        return self.repositories.tours.list_tours(site_id, guide_id, status, starting_after)
