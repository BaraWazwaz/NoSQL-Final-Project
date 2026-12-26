from __future__ import annotations

from typing import Any

from ..errors import Conflict, Forbidden, Invalid, NotFound
from ..models.common import Lang, Page
from ..models.entities import Account, GuestHouse, NearbyRef, Site, Visitor
from ..models.enums import ReviewTarget, SearchKind, TourStatus
from ..models.inputs import PlaceIn
from .base import CATALOG_PREFIX, Ctx, new_id, page_of
from .references import References, nearby_ref

SITE_PAGE_TTL = 60
CURRENT = (TourStatus.SCHEDULED, TourStatus.RUNNING)


def nearby_of(r, data: PlaceIn, own_id: str) -> tuple[list[NearbyRef], list[NearbyRef]]:
    """The admin picks nearby places by id; they are embedded in the order given."""
    def build(repo, ids: list[str], what: str) -> list[NearbyRef]:
        ids = [i for i in dict.fromkeys(ids) if i != own_id]
        found = {p.id: p for p in repo.get_many(ids)}
        if len(found) != len(ids):
            raise Invalid(f"Unknown {what} in the nearby list")
        return [nearby_ref(found[i]) for i in ids]
    return build(r.sites, data.nearby_site_ids, "site"), build(r.guesthouses, data.nearby_guesthouse_ids, "guesthouse")


def index_text(place: Site | GuestHouse) -> dict[str, str]:
    """What a search can find a place by, per language: name, description, city and, for a guesthouse, its services."""
    parts = [place.name, place.description, *(place.services if isinstance(place, GuestHouse) else [])]
    text = {lang: ". ".join(filter(None, (getattr(part, lang) for part in parts))) for lang in ("ar", "en")}
    return {k: f"{v}. {place.city}" for k, v in text.items() if v}


def interests_of(actor: Account) -> str:
    """A visitor's interests as one question for the semantic search."""
    if not isinstance(actor, Visitor):
        raise Forbidden("Only visitors have interests to recommend by")
    return ", ".join(actor.interests)


class SiteService:
    def __init__(self, ctx: Ctx, refs: References):
        self.ctx, self.r, self.refs = ctx, ctx.r, refs

    def get(self, id: str) -> Site:
        if (s := self.r.sites.get(id)) is None:
            raise NotFound(f"Site '{id}' not found")
        return s

    def save(self, site: Site) -> None:
        """Store, index for search, and tell the originals of the embedded copies where they are."""
        self.r.search.index(SearchKind.SITE, site.id, index_text(site))
        self.r.sites.save(site)
        self.refs.register("sites", site)

    def create(self, data: PlaceIn) -> Site:
        id = new_id("site")
        nearby_sites, nearby_houses = nearby_of(self.r, data, id)
        site = Site(id=id, **data.model_dump(exclude={"nearby_site_ids", "nearby_guesthouse_ids"}), nearby_sites=nearby_sites, nearby_guesthouses=nearby_houses)
        self.save(site)
        self.ctx.invalidate()
        return site

    def update(self, id: str, data: PlaceIn) -> Site:
        self.get(id)
        nearby_sites, nearby_houses = nearby_of(self.r, data, id)
        new = Site(id=id, **data.model_dump(exclude={"nearby_site_ids", "nearby_guesthouse_ids"}), nearby_sites=nearby_sites, nearby_guesthouses=nearby_houses)
        self.r.search.index(SearchKind.SITE, id, index_text(new))
        site = self.r.sites.change(id, lambda old: new.model_copy(update={"referenced_at": old.referenced_at if old else []}))
        self.refs.register("sites", site)
        self.refs.propagate("sites", site)
        self.ctx.invalidate()
        return site

    def delete(self, id: str) -> None:
        self.get(id)
        if any(name == "tours" for name, _ in self.refs.holders("sites", id)):
            raise Conflict("Site is used by a tour")
        self.refs.forget("sites", id)  # nearby lists and guides' expertise
        self.r.search.delete(SearchKind.SITE, id)
        self.r.sites.delete(id)
        self.ctx.invalidate()

    def list(self, city: str | None, sort_name_in: Lang | None, limit: int, offset: int) -> Page[Site]:
        return page_of(lambda n, o: self.r.sites.list(city, sort_name_in, n, o), limit, offset)

    def search(self, q: str, limit: int, offset: int) -> Page[Site]:
        ids = self.r.search.search(SearchKind.SITE, q, limit + 1, offset)
        return Page(items=self.r.sites.get_many(ids[:limit]), limit=limit, offset=offset, next_offset=offset + limit if len(ids) > limit else None)

    def recommended(self, actor: Account, limit: int, offset: int) -> Page[Site]:
        """The sites closest to the visitor's interests, best first; nothing while the profile has no interests."""
        interests = interests_of(actor)
        return self.search(interests, limit, offset) if interests else Page(items=[], limit=limit, offset=offset, next_offset=None)

    def page(self, id: str) -> dict[str, Any]:
        """Everything the site screen shows. Cached; the caller counts the view."""
        page, hit = self.ctx.cached(f"{CATALOG_PREFIX}site:{id}", lambda: self._build_page(id), SITE_PAGE_TTL)
        return {**page, "cached": hit}

    def _build_page(self, id: str) -> dict[str, Any]:
        site = self.get(id)
        count, average = self.r.reviews.rating_summary(ReviewTarget.SITE, id)
        return {
            "site": site.model_dump(mode="json"),
            "guides": [g.model_dump(mode="json", exclude={"email"}) for g in self.r.accounts.list_guides(id, None, 20, 0)],
            "current_tours": [t.model_dump(mode="json", exclude={"participants"}) for t in self.r.tours.list(id, None, CURRENT, None, False, 10, 0)],
            "reviews": [r.model_dump(mode="json", exclude={"sentiment_score"}) for r in self.r.reviews.list(ReviewTarget.SITE, id, None, "newest", 5, 0)],
            "rating": {"count": count, "average": average},
        }
