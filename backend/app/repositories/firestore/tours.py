"""Tours in Firestore."""
from __future__ import annotations

from pydantic import TypeAdapter

from ...errors import CapacityExceeded, DuplicateBooking, NotFound
from ...models.entities import Tour
from .. import abstract as A
from .documents import Documents


class FirestoreTourRepository(Documents[Tour], A.TourRepository):
    name, adapter = "tours", TypeAdapter(Tour)

    def dump(self, entity):
        return super().dump(entity) | {"site_ids": [s.id for s in entity.sites]}

    def list(self, site_id, guide_id, statuses, name, newest_first, limit, offset):
        return self.find(("site_ids", "array_contains", site_id or None), ("guide.id", "==", guide_id or None), ("status", "in", statuses),
                         limit=limit, offset=offset, sort="starts_at", descending=newest_first,
                         keep=(lambda t: t.title.contains(name)) if name else None)

    def add_participant(self, id, visitor):
        def add(tour):
            if tour is None:
                raise NotFound("Tour not found")
            if any(p.id == visitor.id for p in tour.participants):
                raise DuplicateBooking("You already have a seat on this tour")
            if len(tour.participants) >= tour.capacity:
                raise CapacityExceeded("The tour is full")
            tour.participants.append(visitor)
            return tour
        self.change(id, add)

    def remove_participant(self, id, visitor_id):
        def remove(tour):
            if tour is None or all(p.id != visitor_id for p in tour.participants):
                return None
            tour.participants = [p for p in tour.participants if p.id != visitor_id]
            return tour
        self.change(id, remove)
