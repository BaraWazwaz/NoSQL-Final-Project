from __future__ import annotations

import json
from collections.abc import Collection

from ..errors import Conflict, Forbidden, Invalid
from ..models.common import Page
from ..models.entities import Account, Guide, Tour, TourView
from ..models.enums import TourStatus
from ..models.inputs import TourIn
from .base import TOURS_PREFIX, Ctx, has_role, load_tour, new_id, page_of
from .bookings import BookingService
from .references import References, guide_ref, site_ref
from ..models.enums import Role

TOUR_LIST_TTL = 120


class TourService:
    def __init__(self, ctx: Ctx, refs: References, bookings: BookingService):
        self.ctx, self.r, self.refs, self.bookings = ctx, ctx.r, refs, bookings

    def get(self, id: str) -> Tour:
        self.bookings.expire_due()
        return load_tour(self.r, id)

    def view(self, t: Tour) -> TourView:
        return TourView(**t.model_dump(), seats_left=max(t.capacity - len(t.participants), 0) if t.status == TourStatus.SCHEDULED else 0)

    def _sites(self, site_ids: list[str]):
        found = {s.id: s for s in self.r.sites.get_many(list(dict.fromkeys(site_ids)))}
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
        if data.starts_at <= self.ctx.now():
            raise Invalid("A tour must start in the future")
        tour = Tour(id=new_id("tour"), **data.model_dump(exclude={"site_ids"}), guide=guide_ref(guide), sites=self._sites(data.site_ids))
        self.r.tours.save(tour)
        self.refs.register("tours", tour)
        self.ctx.invalidate()
        return tour

    def _own(self, id: str, actor: Account, *, desk_ok: bool = False) -> Tour:
        t = self.get(id)
        if not (t.guide.id == actor.id or (desk_ok and has_role(actor, Role.DESK))):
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
        updated = Tour(id=id, **data.model_dump(exclude={"site_ids"}), guide=t.guide, sites=self._sites(data.site_ids), participants=t.participants,
                       status=t.status, referenced_at=t.referenced_at)
        self.r.tours.save(updated)
        self.refs.register("tours", updated)
        self.refs.propagate("tours", updated)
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
        """The guide (or the desk) aborts a SCHEDULED or RUNNING tour: every booking is refunded in full."""
        t = self._own(id, actor, desk_ok=True)
        if t.status not in (TourStatus.SCHEDULED, TourStatus.RUNNING):
            raise Conflict(f"A {t.status} tour cannot be cancelled")
        t.status = TourStatus.CANCELLED
        self.r.tours.save(t)
        count = self.bookings.cancel_all_for_tour(id)
        self.ctx.invalidate()
        return load_tour(self.r, id), count

    def list(self, site_id, guide_id, statuses, name, newest_first, limit, offset) -> Page[Tour]:
        """Cached, one entry per combination of filters and page. The entry holds the participants: the API hides them per reader.
        A hit reads no other database, so an unpaid seat that just expired can look taken for up to TOUR_LIST_TTL seconds."""
        def load() -> dict:
            self.bookings.expire_due()
            return page_of(lambda n, o: self.r.tours.list(site_id, guide_id, statuses, name, newest_first, n, o), limit, offset).model_dump(mode="json")
        filters = [site_id, guide_id, sorted(statuses) if statuses else None, name and name.lower(), newest_first, limit, offset]
        page, _ = self.ctx.cached(TOURS_PREFIX + json.dumps(filters, ensure_ascii=False), load, TOUR_LIST_TTL)
        return Page[Tour].model_validate(page)
