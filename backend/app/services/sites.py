from __future__ import annotations

from typing import Any

from ..errors import Conflict, Invalid, NotFound
from ..models.common import Lang, Page
from ..models.entities import NearbyRef, Site, SiteIn, TourSiteRef
from ..models.enums import ReviewTarget, SearchKind, TourStatus
from .base import CATALOG_PREFIX, Ctx, nearby_refs, new_id, page_of
from .cities import city_ref

SITE_PAGE_TTL = 60
CURRENT = (TourStatus.SCHEDULED, TourStatus.RUNNING)


class SiteService:
    def __init__(self, ctx: Ctx):
        self.ctx, self.r = ctx, ctx.r

    def get(self, id: str) -> Site:
        if (s := self.r.sites.get(id)) is None:
            raise NotFound(f"Site '{id}' not found")
        return s

    def _build(self, id: str, data: SiteIn) -> Site:
        if (city := self.r.cities.get(data.city_id)) is None:
            raise Invalid(f"Unknown city '{data.city_id}'")
        sites, houses = nearby_refs(self.r, data.nearby_site_ids, data.nearby_guesthouse_ids, id)
        body = data.model_dump(exclude={"city_id", "nearby_site_ids", "nearby_guesthouse_ids"})
        return Site(**body, id=id, city=city_ref(city), nearby_sites=sites, nearby_guesthouses=houses)

    def _save(self, site: Site) -> None:
        self.r.search.index(SearchKind.SITE, site.id, {k: v for k, v in
                            {"ar": " ".join(filter(None, [site.name.ar, site.description.ar])),
                             "en": " ".join(filter(None, [site.name.en, site.description.en]))}.items() if v})
        self.r.sites.save(site)

    def create(self, data: SiteIn) -> Site:
        site = self._build(new_id("site"), data)
        self._save(site)
        self.ctx.invalidate()
        return site

    def update(self, id: str, data: SiteIn) -> Site:
        self.get(id)
        site = self._build(id, data)
        self._save(site)
        ref = NearbyRef(id=id, name=site.name, location=site.location)
        for repo in (self.r.sites, self.r.guesthouses):  # copies of this site inside other places
            for place in repo.with_nearby_site(id):
                place.nearby_sites = [ref if n.id == id else n for n in place.nearby_sites]
                repo.save(place)
        for t in self.r.tours.with_site(id):  # tours embed the site's name
            t.sites = [TourSiteRef(id=id, name=site.name) if s.id == id else s for s in t.sites]
            self.r.tours.save(t)
        self.ctx.invalidate()
        return site

    def delete(self, id: str) -> None:
        self.get(id)
        if self.r.tours.with_site(id):
            raise Conflict("Site is used by a tour")
        for repo in (self.r.sites, self.r.guesthouses):
            for place in repo.with_nearby_site(id):
                place.nearby_sites = [n for n in place.nearby_sites if n.id != id]
                repo.save(place)
        self.r.accounts.remove_site_expertise(id)
        self.r.search.delete(SearchKind.SITE, id)
        self.r.sites.delete(id)
        self.ctx.invalidate()

    def list(self, city_id: str | None, sort_name_in: Lang | None, limit: int, offset: int) -> Page[Site]:
        return page_of(lambda n, o: self.r.sites.list(city_id, sort_name_in, n, o), limit, offset)

    def search(self, q: str, limit: int, offset: int) -> Page[Site]:
        ids = self.r.search.search(SearchKind.SITE, q, limit + 1, offset)
        sites = self.r.sites.get_many(ids)
        return Page(items=sites[:limit], limit=limit, offset=offset, next_offset=offset + limit if len(ids) > limit else None)

    def page(self, id: str) -> dict[str, Any]:
        """Everything the site screen shows: the site (title, city, location, description, images, nearby places),
        guides with experience here, current tours featuring it, and reviews. Cached; the caller counts the view."""
        page, hit = self.ctx.cached(f"{CATALOG_PREFIX}site:{id}", lambda: self._build_page(id), SITE_PAGE_TTL)
        return {**page, "cached": hit}

    def _build_page(self, id: str) -> dict[str, Any]:
        site = self.get(id)
        guides = self.r.accounts.list_guides(id, None, 20, 0)
        tours = self.r.tours.list(id, None, CURRENT, None, False, 10, 0)
        reviews = self.r.reviews.list(ReviewTarget.SITE, id, None, "newest", 5, 0)
        count, avg = self.r.reviews.rating_summary(ReviewTarget.SITE, id)
        return {
            "site": site.model_dump(mode="json"),
            "guides": [{"id": g.id, "name": g.name.model_dump(), "languages": g.languages} for g in guides],
            "current_tours": [t.model_dump(mode="json") for t in tours],
            "reviews": [r.model_dump(mode="json") for r in reviews],
            "rating": {"count": count, "average": avg},
        }
