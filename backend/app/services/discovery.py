"""Cross-database reads: the site page, search (one kind at a time) and recommendations."""
from __future__ import annotations

from datetime import timedelta
from typing import Any

from ..models.common import Page
from ..models.entities import Account
from ..models.enums import ListingType, ReviewTarget, SearchKind, TourStatus
from .accounts import AccountService
from .base import CATALOG_PREFIX, Ctx
from .catalog import GuestHouseService, SiteService, TourService
from .reviews import ReviewService

SITE_PAGE_TTL = 60
PUBLIC_KINDS = (SearchKind.SITE, SearchKind.TOUR, SearchKind.GUESTHOUSE, SearchKind.GUIDE, SearchKind.REVIEW)


class DiscoveryService:
    def __init__(self, ctx: Ctx, sites: SiteService, tours: TourService, guesthouses: GuestHouseService,
                 accounts: AccountService, reviews: ReviewService):
        self.ctx, self.sites, self.tours, self.guesthouses, self.accounts, self.reviews = ctx, sites, tours, guesthouses, accounts, reviews

    # ------------------------------------------------------------- site page
    def site_page(self, site_id: str) -> dict[str, Any]:
        """One call, four databases: the example from the assignment brief.

        document store -> site, guides, tours, reviews   analytics -> visit statistics
        search         -> similar places                 cache -> serves the whole page when warm

        The guide/tour/review lists are previews (a few items); each has its own paginated endpoint.
        """
        key = f"{CATALOG_PREFIX}site:{site_id}:page"
        page, hit = self.ctx.cached(key, lambda: self._build_site_page(site_id), SITE_PAGE_TTL)
        page["served_from"]["cache"] = "hit" if hit else "miss"
        return page

    def _build_site_page(self, site_id: str) -> dict[str, Any]:
        site = self.sites.get(site_id)
        now = self.ctx.now()
        guides = self.accounts.guides(site_id, limit=10, offset=0).items
        tours = self.tours.list(site_id=site_id, status=TourStatus.SCHEDULED, limit=10, offset=0).items
        top_reviews = self.reviews.for_target(ReviewTarget.SITE, site_id, limit=5).items
        served = {"site": "document_store", "guides": "document_store", "upcoming_tours": "document_store",
                  "top_reviews": "document_store", "stats": "analytics", "similar_sites": "search"}
        try:  # a down analytics or search database degrades the page instead of breaking it
            totals = self.ctx.analytics.totals(ListingType.SITE, site_id)
            monthly = self.ctx.analytics.timeseries(ListingType.SITE, site_id, "ATTENDANCE", "month", start=now - timedelta(days=365))
        except Exception:  # noqa: BLE001
            totals, monthly, served["stats"] = None, [], "unavailable"
        try:
            similar = self.ctx.search.similar(SearchKind.SITE, site_id, limit=3)
        except Exception:  # noqa: BLE001
            similar, served["similar_sites"] = [], "unavailable"
        return {
            "site": site.model_dump(mode="json"),
            "guides": [{"id": g.id, "name": g.name.model_dump(), "languages": g.languages} for g in guides],
            "upcoming_tours": [self.tours.view(t).model_dump(mode="json") for t in tours],
            "top_reviews": [r.model_dump(mode="json") for r in top_reviews],
            "rating": self.reviews.summary(ReviewTarget.SITE, site_id),
            "stats": {"totals": totals, "attendance_by_month": [p.model_dump(mode="json") for p in monthly]},
            "similar_sites": [{"id": h.id, "score": h.score, "name": (s.name.model_dump() if (s := self.sites.repo.find(h.id)) else None)} for h in similar],
            "served_from": served,
        }

    # ---------------------------------------------------------------- search
    def search(self, kind: SearchKind, q: str, limit: int, offset: int) -> Page[dict]:
        """Semantic search inside ONE kind. Each kind has its own endpoint; kinds are never mixed."""
        if kind not in PUBLIC_KINDS:
            raise ValueError(kind)
        hits = self.ctx.search.search(q, kind, offset + limit + 1)
        window = hits[offset:offset + limit]
        return Page(items=[d for h in window if (d := self._describe(h.kind, h.id, h.score))], limit=limit, offset=offset,
                    next_offset=offset + limit if len(hits) > offset + limit else None)

    def _describe(self, kind: str, id: str, score: float) -> dict | None:
        base = {"id": id, "score": score}
        if kind == SearchKind.SITE and (s := self.sites.repo.find(id)):
            return {**base, "name": s.name.model_dump(), "description": s.description.model_dump(), "city": s.city.name.model_dump()}
        if kind == SearchKind.TOUR and (t := self.tours.repo.find(id)):
            return {**base, "title": t.title.model_dump(), "description": t.description.model_dump(), "starts_at": t.starts_at.isoformat()}
        if kind == SearchKind.GUESTHOUSE and (g := self.guesthouses.repo.find(id)):
            return {**base, "name": g.name.model_dump(), "description": g.description.model_dump(), "city": g.city.name.model_dump()}
        if kind == SearchKind.GUIDE and (a := self.accounts.repo.find(id)):
            return {**base, "name": a.name.model_dump(), "bio": a.bio.model_dump() if a.bio else None, "languages": a.languages}
        if kind == SearchKind.REVIEW and (r := self.reviews.reviews.find(id)):
            return {**base, "text": r.text, "lang": r.lang, "rating": r.rating, "sentiment": r.sentiment,
                    "target_type": r.target_type, "target_id": r.target_id}
        return None  # indexed but deleted meanwhile

    # ------------------------------------------------------- recommendations
    def recommendations(self, actor: Account, limit: int = 5) -> dict[str, Any]:
        """Driven entirely by the vector database.

        1. A taste query (the visitor's interests plus the descriptions of sites they attended) is
           matched against sites and tours.
        2. The visitor's own embedding is compared with other visitors'; the sites those visitors
           attended, most common first, become 'visitors like you also visited'.
        """
        visited = self.accounts.visited_sites(actor.id)
        taste = [" ".join(actor.interests)]
        for sid in visited:
            if s := self.sites.repo.find(sid):
                taste.append(s.description.pick(actor.preferred_locale))
        query = " ".join(t for t in taste if t).strip()
        out: dict[str, Any] = {"matching_sites": [], "matching_tours": [], "similar_visitors_also_visited": []}
        if not query:
            return out
        self.accounts.reindex(actor)  # make sure the visitor's own embedding is current
        sites = self.ctx.search.search(query, SearchKind.SITE, limit + len(visited))
        out["matching_sites"] = [d for h in sites if h.id not in visited and (d := self._describe(h.kind, h.id, h.score))][:limit]
        tours = [d for h in self.ctx.search.search(query, SearchKind.TOUR, limit * 3) if (d := self._describe(h.kind, h.id, h.score))]
        now = self.ctx.now().isoformat()
        out["matching_tours"] = [t for t in tours if t["starts_at"] > now][:limit]
        counts: dict[str, int] = {}
        for peer in self.ctx.search.similar(SearchKind.VISITOR, actor.id, limit=10):
            for sid in filter(None, str(peer.metadata.get("visited", "")).split(",")):
                if sid not in visited:
                    counts[sid] = counts.get(sid, 0) + 1
        for sid, n in sorted(counts.items(), key=lambda x: (-x[1], x[0]))[:limit]:
            if s := self.sites.repo.find(sid):
                out["similar_visitors_also_visited"].append({"id": sid, "name": s.name.model_dump(), "visitors_like_you": n})
        return out
