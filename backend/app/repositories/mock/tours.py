"""Tours in memory."""

from __future__ import annotations

from ...tracing import traced
from ...errors import CapacityExceeded, DuplicateBooking, NotFound
from ...models.entities import Tour, VisitorRef
from .. import abstract
from .store import InMemoryCollection, lock, page


@traced
class MockTourRepository(InMemoryCollection[Tour], abstract.TourRepository):
    def list_page(self, site_id, guide_id, statuses, name, newest_first, limit, offset):
        rows = self.all()
        if site_id:
            rows = [t for t in rows if any(site.id == site_id for site in t.sites)]
        if guide_id:
            rows = [t for t in rows if t.guide.id == guide_id]
        if statuses is not None:
            rows = [t for t in rows if t.status in statuses]
        if name:
            rows = [t for t in rows if t.title.contains(name)]
        rows.sort(key=lambda t: t.starts_at, reverse=newest_first)
        return page(rows, limit, offset)

    def add_participant(self, id, visitor: VisitorRef):
        with lock:
            tour = self.rows.get(id)
            if tour is None:
                raise NotFound("Tour not found")
            if any(p.id == visitor.id for p in tour.participants):
                raise DuplicateBooking("You already have a seat on this tour")
            if len(tour.participants) >= tour.capacity:
                raise CapacityExceeded("The tour is full")
            tour.participants.append(visitor)

    def remove_participant(self, id, visitor_id):
        with lock:
            if tour := self.rows.get(id):
                tour.participants = [p for p in tour.participants if p.id != visitor_id]
