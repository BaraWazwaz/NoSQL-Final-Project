from __future__ import annotations

from typing import Any, cast

from ..tracing import traced
from ..errors import Conflict, Forbidden, Invalid, NotFound
from ..models.entities import Account, GuestHouse, NearbyRef, Site, Visitor
from ..models.enums import ReviewTarget, SearchKind, TourStatus
from ..models.inputs import PlaceIn
from .context import SITE_PAGE, ServiceContext
from .helpers import new_entity_id, SEARCH_CAP
from ..models.summaries import PlaceRef
from .references import References, nearby_ref, place_ref

SITE_PAGE_TTL = 60


def nearby_of(r, data: PlaceIn, own_id: str) -> tuple[list[NearbyRef], list[NearbyRef]]:
    """The admin picks nearby places by id; they are embedded in the order given."""

    def build(repo, ids: list[str], what: str) -> list[NearbyRef]:
        ids = [i for i in dict.fromkeys(ids) if i != own_id]
        found = {p.id: p for p in repo.get_many_by_ids(ids)}
        if len(found) != len(ids):
            raise Invalid(f"Unknown {what} in the nearby list")
        return [nearby_ref(found[i]) for i in ids]

    return build(r.sites, data.nearby_site_ids, "site"), build(r.guesthouses, data.nearby_guesthouse_ids, "guesthouse")


def index_text(place: Site | GuestHouse) -> dict[str, str]:
    """What a search can find a place by, per language: name, description, city and, for a guesthouse, its services."""
    parts = [place.name, place.description, *(place.services if isinstance(place, GuestHouse) else [])]
    index = {}
    for language in ("ar", "en"):
        sentences = [getattr(part, language) for part in parts]
        text = ". ".join(sentence for sentence in sentences if sentence)
        if text:
            index[language] = f"{text}. {place.city}"
    return index


def interests_of(actor: Account) -> str:
    """A visitor's interests as one question for the semantic search."""
    if not isinstance(actor, Visitor):
        raise Forbidden("Only visitors have interests to recommend by")
    return ", ".join(actor.interests)


@traced
class SiteService:
    def __init__(self, context: ServiceContext, references: References):
        self.context, self.repositories, self.references = context, context.repositories, references

    def get(self, id: str) -> Site:
        if (s := self.repositories.sites.get(id)) is None:
            raise NotFound(f"Site '{id}' not found")
        return s

    def store_and_register(self, site: Site) -> None:
        """Store, index for search, and tell the originals of the embedded copies where they are."""
        self.repositories.search.index(SearchKind.SITE, site.id, index_text(site))
        self.repositories.sites.insert_or_replace(site)
        self.references.register("sites", site)

    def create(self, data: PlaceIn) -> Site:
        id = new_entity_id("site")
        nearby_sites, nearby_houses = nearby_of(self.repositories, data, id)
        site = Site(
            id=id,
            **data.model_dump(exclude={"nearby_site_ids", "nearby_guesthouse_ids"}),
            nearby_sites=nearby_sites,
            nearby_guesthouses=nearby_houses,
        )
        self.store_and_register(site)
        return site

    def update(self, id: str, data: PlaceIn) -> Site:
        self.get(id)
        nearby_sites, nearby_houses = nearby_of(self.repositories, data, id)
        new = Site(
            id=id,
            **data.model_dump(exclude={"nearby_site_ids", "nearby_guesthouse_ids"}),
            nearby_sites=nearby_sites,
            nearby_guesthouses=nearby_houses,
        )
        self.repositories.search.index(SearchKind.SITE, id, index_text(new))
        site = cast(
            Site,
            self.repositories.sites.update_atomically(
                id, lambda old: new.model_copy(update={"referenced_at": old.referenced_at if old else []})
            ),
        )
        self.references.register("sites", site)
        self.references.propagate("sites", site)
        self.context.forget_cached_site_pages(id)
        return site

    def delete(self, id: str) -> None:
        self.get(id)
        if any(name == "tours" for name, _ in self.references.holders("sites", id)):
            raise Conflict("Site is used by a tour")
        self.references.forget("sites", id)  # nearby lists and guides' expertise
        self.repositories.search.delete(SearchKind.SITE, id)
        self.repositories.sites.delete(id)
        self.context.forget_cached_site_pages(id)

    def list_by_city(self, city: str | None) -> list[PlaceRef]:
        return [place_ref(p) for p in self.repositories.sites.list_by_city(city)]

    def search(self, q: str) -> list[PlaceRef]:
        ids = self.repositories.search.search(SearchKind.SITE, q, SEARCH_CAP)
        return [place_ref(p) for p in self.repositories.sites.get_many_by_ids(ids)]

    def recommended(self, actor: Account) -> list[PlaceRef]:
        """The closest to the visitor's interests, best first; nothing while the profile has no interests."""
        interests = interests_of(actor)
        return self.search(interests) if interests else []

    def page(self, id: str) -> dict[str, Any]:
        """Everything the site screen shows. Cached; the caller counts the view."""
        page, hit = self.context.cache_aside(SITE_PAGE + id, lambda: self._build_page(id), SITE_PAGE_TTL)
        return {**page, "cached": hit}

    def _build_page(self, id: str) -> dict[str, Any]:
        site = self.get(id)
        count, average = self.repositories.reviews.rating_summary(ReviewTarget.SITE, id)
        return {
            "site": site.model_dump(mode="json"),
            "guides": [
                g.model_dump(mode="json", exclude={"email"}) for g in self.repositories.accounts.list_guides(id)
            ],
            "current_tours": [
                t.model_dump(mode="json", exclude={"participants"})
                for t in self.repositories.tours.list_tours(id, None, None, self.context.now())
                if t.status == TourStatus.SCHEDULED
            ],
            "reviews": [
                r.model_dump(mode="json", exclude={"sentiment_score"})
                for r in self.repositories.reviews.list_reviews(id)[:5]
            ],
            "rating": {"count": count, "average": average},
        }
