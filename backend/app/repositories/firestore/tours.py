"""Tours in Firestore."""

from __future__ import annotations

from pydantic import TypeAdapter

from ...tracing import traced
from ...errors import CapacityExceeded, DuplicateBooking, NotFound
from ...models.entities import Tour
from .. import abstract
from .documents import FirestoreCollection


@traced
class FirestoreTourRepository(FirestoreCollection[Tour], abstract.TourRepository):
    name, adapter = "tours", TypeAdapter(Tour)

    def to_stored_document(self, entity):
        return super().to_stored_document(entity) | {"site_ids": [s.id for s in entity.sites]}

    def list_tours(self, site_id, guide_id, status, starting_after):
        return self.find_documents(
            ("site_ids", "array_contains", site_id),
            ("guide.id", "==", guide_id),
            ("status", "==", status),
            ("starts_at", ">=", starting_after),
            order_by="starts_at",
        )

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

        self.update_atomically(id, add)

    def remove_participant(self, id, visitor_id):
        def remove(tour):
            if tour is None or all(p.id != visitor_id for p in tour.participants):
                return None
            tour.participants = [p for p in tour.participants if p.id != visitor_id]
            return tour

        self.update_atomically(id, remove)
