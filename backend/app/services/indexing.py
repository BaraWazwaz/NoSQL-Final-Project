"""Turns entities into search documents. One document per entity; text is bilingual."""
from __future__ import annotations

from ..controllers.search import SearchDocument
from ..models.entities import Account, GuestHouse, Review, Site, Tour
from ..models.enums import SearchKind


def _txt(*parts) -> dict[str, str]:
    out = {}
    for lang in ("ar", "en"):
        joined = ". ".join(getattr(p, lang) for p in parts if p is not None and getattr(p, lang))
        if joined:
            out[lang] = joined
    return out


def site_doc(s: Site) -> SearchDocument:
    return SearchDocument(id=s.id, kind=SearchKind.SITE, text=_txt(s.name, s.description), metadata={"city_id": s.city.id})


def tour_doc(t: Tour) -> SearchDocument:
    return SearchDocument(id=t.id, kind=SearchKind.TOUR, text=_txt(t.title, t.description), metadata={"guide_id": t.guide_id})


def guesthouse_doc(g: GuestHouse) -> SearchDocument:
    return SearchDocument(id=g.id, kind=SearchKind.GUESTHOUSE, text=_txt(g.name, g.description, *g.services), metadata={"city_id": g.city.id})


def guide_doc(a: Account) -> SearchDocument:
    return SearchDocument(id=a.id, kind=SearchKind.GUIDE, text=_txt(a.name, a.bio, *a.services), metadata={"languages": ",".join(a.languages)})


def review_doc(r: Review) -> SearchDocument:
    return SearchDocument(id=r.id, kind=SearchKind.REVIEW, text={r.lang: r.text},
                          metadata={"target_type": r.target_type, "target_id": r.target_id, "rating": r.rating})


def visitor_doc(a: Account, visited_site_ids: list[str]) -> SearchDocument:
    """A visitor's taste: their interests. `visited` lists the sites they attended, so 'visitors like you
    also visited' is one similarity query. Never exposed by the public search endpoints."""
    text = {a.preferred_locale: " ".join(a.interests)} if a.interests else {}
    return SearchDocument(id=a.id, kind=SearchKind.VISITOR, text=text, metadata={"visited": ",".join(visited_site_ids)})
