from __future__ import annotations

from datetime import datetime

from ...controllers.document_store import Filter
from ...errors import Conflict, Forbidden, Invalid
from ...models.common import Page, paginate
from ...models.entities import Account, Site, Tour, TourIn, TourSiteRef, TourView
from ...models.enums import Role, TourStatus
from .. import indexing
from ..base import Ctx, Repo, has_role, new_id


def status_at(tour: Tour, now: datetime) -> TourStatus:
    """The tour's status for the given moment. Cancellation is the only status that is not about time."""
    if tour.status == TourStatus.CANCELLED:
        return TourStatus.CANCELLED
    if now < tour.starts_at:
        return TourStatus.SCHEDULED
    return TourStatus.RUNNING if now < tour.ends_at else TourStatus.COMPLETED


class TourService:
    def __init__(self, ctx: Ctx):
        self.ctx = ctx
        self.repo = Repo(ctx, "tours", Tour)
        self._sites = Repo(ctx, "sites", Site)
        self._accounts = Repo(ctx, "accounts", Account)

    def _snapshot(self, tour: Tour) -> Tour:
        guide = self._accounts.find(tour.guide_id)
        if guide is None or guide.role != Role.GUIDE:
            raise Invalid(f"'{tour.guide_id}' is not a guide")
        sites = []
        for sid in tour.site_ids:
            s = self._sites.find(sid)
            if s is None:
                raise Invalid(f"Unknown site '{sid}'")
            sites.append(TourSiteRef(id=s.id, name=s.name))
        tour.guide_name, tour.sites = guide.name, sites
        return tour

    def create(self, data: TourIn) -> Tour:
        if data.starts_at <= self.ctx.now():
            raise Invalid("A tour must start in the future")
        tour = self._snapshot(Tour(**data.model_dump(), id=new_id("tour")))
        self.repo.save(tour)
        self.ctx.index([indexing.tour_doc(tour)])
        self.ctx.invalidate()
        return tour

    def get(self, id: str) -> Tour:
        tour = self.repo.get(id)
        tour.status = status_at(tour, self.ctx.now())
        return tour

    def update(self, id: str, data: TourIn) -> Tour:
        tour = self.get(id)
        if tour.status != TourStatus.SCHEDULED:
            raise Conflict(f"A {tour.status} tour cannot be edited")
        booked = self.occupied(tour)
        if booked and (data.starts_at != tour.starts_at or data.ends_at != tour.ends_at):
            raise Conflict("Cannot move a tour that already has bookings; cancel it and create another")
        if data.capacity < booked:
            raise Conflict(f"Capacity cannot go below the {booked} seats already taken")
        updated = self._snapshot(Tour(**data.model_dump(), id=id, status=TourStatus.SCHEDULED))
        self.repo.save(updated)
        self.ctx.index([indexing.tour_doc(updated)])
        self.ctx.invalidate()
        return updated

    def mark_cancelled(self, tour: Tour) -> None:
        """Only stores the status; BookingService.cancel_tour refunds the bookings."""
        if tour.status != TourStatus.SCHEDULED:
            raise Conflict(f"Only a SCHEDULED tour can be cancelled (this one is {tour.status})")
        tour.status = TourStatus.CANCELLED
        self.repo.save(tour)
        self.ctx.invalidate()

    def site_changed(self, site: Site) -> None:
        for t in self.repo.query(Filter("site_ids", "array-contains", site.id)):
            self.repo.save(self._snapshot(t))

    def occupied(self, tour: Tour) -> int:
        return self.ctx.store.occupied_units(
            listing_type="TOUR", listing_id=tour.id, room_type_id=None,
            window_start=tour.starts_at, window_end=tour.ends_at, now=self.ctx.now(),
        )

    def view(self, tour: Tour) -> TourView:
        tour.status = status_at(tour, self.ctx.now())
        left = 0 if tour.status != TourStatus.SCHEDULED else max(tour.capacity - self.occupied(tour), 0)
        return TourView(**tour.model_dump(), seats_left=left)

    def list(self, *, site_id: str | None = None, guide_id: str | None = None, status: TourStatus | None = None,
             limit: int, offset: int) -> Page[Tour]:
        filters = []
        if site_id:
            filters.append(Filter("site_ids", "array-contains", site_id))
        if guide_id:
            filters.append(Filter("guide_id", "==", guide_id))
        now = self.ctx.now()
        tours = self.repo.query(*filters)
        for t in tours:
            t.status = status_at(t, now)
        if status:
            tours = [t for t in tours if t.status == status]
        # upcoming first (soonest first); everything else most recent first
        tours.sort(key=lambda t: t.starts_at, reverse=status not in (None, TourStatus.SCHEDULED, TourStatus.RUNNING))
        return paginate(tours, limit, offset)

    def advance_statuses(self) -> int:
        """Store RUNNING / COMPLETED once their time has come (called by the background sweeper)."""
        now, n = self.ctx.now(), 0
        for stored in (TourStatus.SCHEDULED, TourStatus.RUNNING):
            for t in self.repo.query(Filter("status", "==", stored.value)):
                current = status_at(t, now)
                if current != t.status:
                    t.status = current
                    self.repo.save(t)
                    n += 1
        if n:
            self.ctx.invalidate()
        return n

    def require_guide_of(self, tour: Tour, actor: Account) -> None:
        if not (has_role(actor, Role.DESK) or (actor.role == Role.GUIDE and actor.id == tour.guide_id)):
            raise Forbidden("Only the tour's guide or the desk can do this")
