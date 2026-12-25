from __future__ import annotations

from collections.abc import Collection

from ..errors import Conflict, Forbidden, Invalid, NotFound
from ..models.common import Page
from ..models.entities import Account, Tour, TourIn, TourSiteRef, TourView
from ..models.enums import Role, TourStatus
from .base import Ctx, has_role, new_id, page_of
from .bookings import BookingService


class TourService:
    def __init__(self, ctx: Ctx, bookings: BookingService):
        self.ctx, self.r, self.bookings = ctx, ctx.r, bookings

    def get(self, id: str) -> Tour:
        if (t := self.r.tours.get(id)) is None:
            raise NotFound(f"Tour '{id}' not found")
        return t

    def view(self, t: Tour) -> TourView:
        booked = self.r.bookings.occupied_units("TOUR", t.id, None, t.starts_at, t.ends_at, self.ctx.now())
        return TourView(**t.model_dump(), booked=booked, seats_left=max(t.capacity - booked, 0) if t.status == TourStatus.SCHEDULED else 0)

    def _sites(self, site_ids: list[str]) -> list[TourSiteRef]:
        found = {s.id: s for s in self.r.sites.get_many(site_ids)}
        if len(found) != len(set(site_ids)):
            raise Invalid("Unknown site in site_ids")
        return [TourSiteRef(id=i, name=found[i].name) for i in site_ids]

    def create(self, data: TourIn, guide: Account) -> Tour:
        if guide.role != Role.GUIDE:
            raise Forbidden("Only guides create tours")
        if data.starts_at <= self.ctx.now():
            raise Invalid("A tour must start in the future")
        tour = Tour(**data.model_dump(exclude={"site_ids"}), id=new_id("tour"), guide_id=guide.id, guide_name=guide.name,
                    site_ids=data.site_ids, sites=self._sites(data.site_ids))
        self.r.tours.save(tour)
        self.ctx.invalidate()
        return tour

    def _own(self, id: str, actor: Account, *, desk_ok: bool = False) -> Tour:
        t = self.get(id)
        if not (t.guide_id == actor.id or (desk_ok and has_role(actor, Role.DESK))):
            raise Forbidden("Only the tour's guide can do this")
        return t

    def update(self, id: str, data: TourIn, actor: Account) -> Tour:
        t = self._own(id, actor)
        if t.status != TourStatus.SCHEDULED:
            raise Conflict(f"A {t.status} tour cannot be edited")
        booked = self.view(t).booked
        if booked and (data.starts_at != t.starts_at or data.ends_at != t.ends_at):
            raise Conflict("Cannot move a tour that already has bookings; cancel it and create another")
        if data.capacity < booked:
            raise Conflict(f"Capacity cannot go below the {booked} seats already taken")
        updated = Tour(**data.model_dump(exclude={"site_ids"}), id=id, guide_id=t.guide_id, guide_name=t.guide_name,
                       site_ids=data.site_ids, sites=self._sites(data.site_ids))
        self.r.tours.save(updated)
        self.ctx.invalidate()
        return updated

    def _move(self, id: str, actor: Account, allowed: Collection[TourStatus], to: TourStatus) -> Tour:
        t = self._own(id, actor)
        if t.status not in allowed:
            raise Conflict(f"A {t.status} tour cannot become {to}")
        t.status = to
        self.r.tours.save(t)
        self.ctx.invalidate()
        return t

    def start(self, id: str, actor: Account) -> Tour:
        """After registering the present visitors (POST /bookings/{id}/attend)."""
        return self._move(id, actor, (TourStatus.SCHEDULED,), TourStatus.RUNNING)

    def complete(self, id: str, actor: Account) -> Tour:
        return self._move(id, actor, (TourStatus.RUNNING,), TourStatus.COMPLETED)

    def cancel(self, id: str, actor: Account) -> tuple[Tour, int]:
        """The guide (or the desk) aborts a tour, even a running one: everybody is refunded in full."""
        t = self._own(id, actor, desk_ok=True)
        if t.status not in (TourStatus.SCHEDULED, TourStatus.RUNNING):
            raise Conflict(f"A {t.status} tour cannot be cancelled")
        t.status = TourStatus.CANCELLED
        self.r.tours.save(t)
        n = self.bookings.cancel_all_for_tour(id)
        self.ctx.invalidate()
        return t, n

    def list(self, site_id, guide_id, statuses, name, newest_first, limit, offset) -> Page[Tour]:
        return page_of(lambda n, o: self.r.tours.list(site_id, guide_id, statuses, name, newest_first, n, o), limit, offset)
