"""Cross-database reads: the site page, search results and recommendations."""
from __future__ import annotations

from datetime import timedelta
from typing import Any

from ..controllers.document_store import Filter
from ..models.common import LocalizedText
from ..models.entities import Account, Booking, GuestHouse, Review, Site, Tour
from ..models.enums import BookableType, BookingStatus, ListingType, ReviewTarget, Role, SearchKind, TourStatus
from .base import CATALOG_PREFIX, Ctx, Repo
from .catalog import CatalogService
from .reviews import ReviewService

SITE_PAGE_TTL = 60


class DiscoveryService:
    def __init__(self, ctx: Ctx, catalog: CatalogService, reviews: ReviewService):
        self.ctx, self.catalog, self.reviews = ctx, catalog, reviews
        self.accounts = Repo(ctx, "accounts", Account)
        self.bookings = Repo(ctx, "bookings", Booking)

    # ------------------------------------------------------------- site page
    def site_page(self, site_id: str) -> dict[str, Any]:
        """One call, four databases: the example from the assignment brief.

        document store -> site, guides, tours, reviews   analytics -> visit statistics
        search         -> similar places                 cache -> serves the whole page when warm
        """
        key = f"{CATALOG_PREFIX}site:{site_id}:page"
        page, hit = self.ctx.cached(key, lambda: self._build_site_page(site_id), SITE_PAGE_TTL)
        page["served_from"]["cache"] = "hit" if hit else "miss"
        return page

    def _build_site_page(self, site_id: str) -> dict[str, Any]:
        site = self.catalog.sites.get(site_id)
        now = self.ctx.now()
        guides = self.accounts.query(Filter("role", "==", Role.GUIDE.value), Filter("expertise_site_ids", "array-contains", site_id))
        tours = self.catalog.list_tours(site_id=site_id, upcoming=True, status=TourStatus.SCHEDULED, limit=10)
        top_reviews = self.reviews.for_target(ReviewTarget.SITE, site_id, limit=5)
        served = {"site": "document_store", "guides": "document_store", "upcoming_tours": "document_store",
                  "top_reviews": "document_store", "stats": "analytics", "similar_sites": "search"}
        try:  # a down analytics or search database degrades the page instead of breaking it
            totals = self.ctx.analytics.totals(ListingType.SITE, site_id)
            monthly = self.ctx.analytics.timeseries(ListingType.SITE, site_id, "ATTENDANCE", "month", start=now - timedelta(days=365))
        except Exception:  # noqa: BLE001
            totals, monthly, served["stats"] = None, [], "unavailable"
        try:
            similar = self.ctx.search.similar(SearchKind.SITE, site_id, [SearchKind.SITE], limit=3)
        except Exception:  # noqa: BLE001
            similar, served["similar_sites"] = [], "unavailable"
        return {
            "site": site.model_dump(mode="json"),
            "guides": [{"id": g.id, "name": g.name.model_dump(), "languages": g.languages} for g in guides],
            "upcoming_tours": [self.catalog.view(t).model_dump(mode="json") for t in tours],
            "top_reviews": [r.model_dump(mode="json") for r in top_reviews],
            "rating": self.reviews.summary(ReviewTarget.SITE, site_id),
            "stats": {"totals": totals, "attendance_by_month": [p.model_dump(mode="json") for p in monthly]},
            "similar_sites": [{"id": h.id, "score": h.score, "name": (s.name.model_dump() if (s := self.catalog.sites.find(h.id)) else None)} for h in similar],
            "served_from": served,
        }

    # ---------------------------------------------------------------- search
    def search(self, q: str, kinds: list[SearchKind] | None, limit: int) -> list[dict]:
        hits = self.ctx.search.search(q, kinds, limit)
        return [self._describe(h.kind, h.id, h.score) for h in hits]

    def _describe(self, kind: str, id: str, score: float) -> dict:
        title: LocalizedText | None = None
        snippet = None
        extra: dict[str, Any] = {}
        if kind == SearchKind.SITE and (s := self.catalog.sites.find(id)):
            title, snippet = s.name, s.description.model_dump()
        elif kind == SearchKind.TOUR and (t := self.catalog.tours.find(id)):
            title, snippet = t.title, t.description.model_dump()
        elif kind == SearchKind.GUESTHOUSE and (g := self.catalog.guesthouses.find(id)):
            title, snippet = g.name, g.description.model_dump()
        elif kind == SearchKind.REVIEW and (r := self.reviews.reviews.find(id)):
            snippet = {r.lang: r.text}
            extra = {"target_type": r.target_type, "target_id": r.target_id, "rating": r.rating}
        return {"kind": kind, "id": id, "score": score, "title": title.model_dump() if title else None,
                "snippet": snippet, **extra}

    # ------------------------------------------------------- recommendations
    def recommendations(self, actor: Account, limit: int = 5) -> dict[str, Any]:
        """For one visitor: places matching their interests (search) and places that
        visitors with overlapping interests attended (document store)."""
        mine = self.bookings.query(Filter("account_id", "==", actor.id), Filter("status", "==", BookingStatus.ATTENDED.value))
        seen = {sid for b in mine if b.listing_type == BookableType.TOUR
                for sid in (self.ctx.store.get("tours", b.listing_id) or {}).get("site_ids", [])}
        matches = []
        if actor.interests:
            hits = self.ctx.search.search(" ".join(actor.interests), [SearchKind.SITE, SearchKind.TOUR], limit * 2)
            matches = [self._describe(h.kind, h.id, h.score) for h in hits if not (h.kind == SearchKind.SITE and h.id in seen)][:limit]
        counts: dict[str, int] = {}
        if actor.interests:
            peers = self.accounts.query(Filter("role", "==", Role.VISITOR.value),
                                        Filter("interests", "array-contains-any", actor.interests[:30]))
            for peer in peers:
                if peer.id == actor.id:
                    continue
                for b in self.bookings.query(Filter("account_id", "==", peer.id), Filter("status", "==", BookingStatus.ATTENDED.value)):
                    if b.listing_type == BookableType.TOUR:
                        for sid in (self.ctx.store.get("tours", b.listing_id) or {}).get("site_ids", []):
                            if sid not in seen:
                                counts[sid] = counts.get(sid, 0) + 1
        also = []
        for sid, n in sorted(counts.items(), key=lambda x: (-x[1], x[0]))[:limit]:
            if s := self.catalog.sites.find(sid):
                also.append({"id": sid, "name": s.name.model_dump(), "visitors_with_similar_interests": n})
        return {"matching_interests": matches, "similar_visitors_also_visited": also}
