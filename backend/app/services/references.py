"""Embedded copies and how they stay in step.

A document that others embed (visitor, guide, site, guesthouse, tour) lists in `referenced_at` the documents holding a copy.
After it changes, `propagate` rewrites every copy; `holders` says who really still has one."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel

from ..tracing import traced
from ..models.entities import (
    Booking,
    Account,
    GuestHouse,
    Guide,
    GuideRef,
    ListingRef,
    NearbyRef,
    Site,
    SiteRef,
    Tour,
    Visitor,
    VisitorRef,
)
from ..models.enums import BookableType, TourStatus
from ..models.summaries import AccountRef, BookingRef, PlaceRef, TourRef
from ..repositories.abstract import Repositories


def first(photos):
    return photos[0] if photos else None


def visitor_ref(v: Visitor) -> VisitorRef:
    return VisitorRef(id=v.id, name=v.name, pfp=v.pfp)


def guide_ref(g: Guide) -> GuideRef:
    return GuideRef(id=g.id, name=g.name, pfp=g.pfp)


def site_ref(s: Site) -> SiteRef:
    return SiteRef(id=s.id, name=s.name, photo=first(s.photos))


def account_ref(a: Account) -> AccountRef:
    return AccountRef(id=a.id, name=a.name, role=a.role, pfp=getattr(a, "pfp", None))


def seats_left(t: Tour) -> int:
    """Seats still free; none once the tour has begun."""
    return max(t.capacity - len(t.participants), 0) if t.status == TourStatus.SCHEDULED else 0


def tour_ref(t: Tour) -> TourRef:
    return TourRef(
        id=t.id,
        title=t.title,
        photo=first(t.photos),
        guide=t.guide,
        starts_at=t.starts_at,
        ends_at=t.ends_at,
        price_per_person=t.price_per_person,
        seats_left=seats_left(t),
        status=t.status,
    )


def booking_ref(b: Booking) -> BookingRef:
    return BookingRef(
        id=b.id,
        status=b.status,
        visitor=b.visitor,
        listing=b.listing,
        window_start=b.window_start,
        window_end=b.window_end,
        total_invoice_ils=b.total_invoice_ils,
        expires_at=b.expires_at,
    )


def place_ref(p: Site | GuestHouse) -> PlaceRef:
    return PlaceRef(id=p.id, name=p.name, city=p.city, photo=first(p.photos))


def nearby_ref(p: Site | GuestHouse) -> NearbyRef:
    return NearbyRef(id=p.id, name=p.name, preview=first(p.photos))


def listing_ref(p: Tour | GuestHouse, room_id: str | None = None) -> ListingRef:
    if isinstance(p, Tour):
        return ListingRef(id=p.id, title=p.title, type=BookableType.TOUR)
    return ListingRef(id=p.id, title=p.name, type=BookableType.GUESTHOUSE, room_id=room_id)


def copies_of(doc: Any) -> list[BaseModel]:
    """Every kind of copy others may hold of this document. Only the fields set here are rewritten."""
    if isinstance(doc, Visitor):
        return [visitor_ref(doc)]
    if isinstance(doc, Guide):
        return [guide_ref(doc)]
    if isinstance(doc, Site):
        return [site_ref(doc), nearby_ref(doc)]
    if isinstance(doc, GuestHouse):
        return [nearby_ref(doc), listing_ref(doc)]
    if isinstance(doc, Tour):
        return [listing_ref(doc)]
    return []


def walk(node: Any):
    """Every embedded model inside a document."""
    if isinstance(node, BaseModel):
        yield node
        for name in type(node).model_fields:
            yield from walk(getattr(node, name))
    elif isinstance(node, list):
        for item in node:
            yield from walk(item)


def rewrite(holder: BaseModel, copies: list[BaseModel]) -> bool:
    changed = False
    for node in walk(holder):
        for new in copies:
            if type(node) is type(new) and node.id == new.id:  # type: ignore[attr-defined]
                for field in new.model_fields_set:
                    if getattr(node, field) != getattr(new, field):
                        setattr(node, field, getattr(new, field))
                        changed = True
    return changed


def strip(node: Any, ref_types: tuple[type, ...], id: str) -> None:
    """Remove the copies of one document from the lists of a holder (when the original is deleted)."""
    if isinstance(node, BaseModel):
        for name in type(node).model_fields:
            value = getattr(node, name)
            if isinstance(value, list):
                setattr(node, name, [v for v in value if not (isinstance(v, ref_types) and v.id == id)])
            strip(getattr(node, name), ref_types, id)
    elif isinstance(node, list):
        for item in node:
            strip(item, ref_types, id)


@traced
class References:
    def __init__(self, repositories: Repositories):
        self.repositories = repositories

    def source_of(self, ref: BaseModel) -> tuple[str, Any] | None:
        """The (collection, document) a copy was made from."""
        if isinstance(ref, (VisitorRef, GuideRef)):
            return "accounts", self.repositories.accounts.get(ref.id)
        if isinstance(ref, SiteRef):
            return "sites", self.repositories.sites.get(ref.id)
        if isinstance(ref, ListingRef):
            return (
                ("tours", self.repositories.tours.get(ref.id))
                if ref.type == BookableType.TOUR
                else ("guesthouses", self.repositories.guesthouses.get(ref.id))
            )
        if isinstance(ref, NearbyRef):
            return (
                ("sites", self.repositories.sites.get(ref.id))
                if self.repositories.sites.get(ref.id)
                else ("guesthouses", self.repositories.guesthouses.get(ref.id))
            )
        return None

    def register(self, collection: str, holder: Any) -> None:
        """Call after saving a document that embeds copies: tell each original where its copies are."""
        path = f"{collection}/{holder.id}"
        for node in walk(holder):
            if isinstance(node, (VisitorRef, GuideRef, SiteRef, ListingRef, NearbyRef)) and (
                found := self.source_of(node)
            ):
                name, doc = found
                if doc is not None:
                    self.repositories.collection(name).add_reference(doc.id, path)

    def holders(self, collection: str, id: str) -> list[tuple[str, Any]]:
        """(collection, document) of every document that really holds a copy now."""
        source = self.repositories.collection(collection).get(id)
        types = tuple(type(c) for c in copies_of(source))
        out = []
        for path in source.referenced_at if source else []:
            name, holder_id = path.split("/", 1)
            holder = self.repositories.collection(name).get(holder_id)
            if holder is not None and any(isinstance(n, types) and n.id == id for n in walk(holder)):  # type: ignore[attr-defined]
                out.append((name, holder))
        return out

    def propagate(self, collection: str, source: Any) -> None:
        """After `source` changed, rewrite its copies, and nothing else in the documents that hold them."""
        copies = copies_of(source)
        for path in source.referenced_at:
            name, holder_id = path.split("/", 1)
            self.repositories.collection(name).update_atomically(
                holder_id, lambda holder: holder if holder is not None and rewrite(holder, copies) else None
            )

    def forget(self, collection: str, id: str) -> None:
        """The original is being deleted: remove its copies from the lists that hold them."""
        types = tuple(type(c) for c in copies_of(self.repositories.collection(collection).get(id)))

        def stripped(holder: Any) -> Any:
            strip(holder, types, id)
            return holder

        for name, holder in self.holders(collection, id):
            self.repositories.collection(name).update_atomically(holder.id, stripped)
