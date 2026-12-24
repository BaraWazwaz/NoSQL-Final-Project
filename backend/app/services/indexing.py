"""Turns entities into search documents."""
from __future__ import annotations

from ..controllers.search import SearchDocument
from ..models.entities import GuestHouse, Review, Site, Tour
from ..models.enums import SearchKind


def _txt(*parts) -> dict[str, str]:
    out = {}
    for lang in ("ar", "en"):
        joined = ". ".join(getattr(p, lang) for p in parts if p is not None and getattr(p, lang))
        if joined:
            out[lang] = joined
    return out


def site_doc(s: Site) -> SearchDocument:
    return SearchDocument(id=s.id, kind=SearchKind.SITE, text=_txt(s.name, s.description),
                          metadata={"city_id": s.city.id, "category": s.category})


def tour_doc(t: Tour) -> SearchDocument:
    return SearchDocument(id=t.id, kind=SearchKind.TOUR, text=_txt(t.title, t.description),
                          metadata={"guide_id": t.guide_id})


def guesthouse_doc(g: GuestHouse) -> SearchDocument:
    return SearchDocument(id=g.id, kind=SearchKind.GUESTHOUSE, text=_txt(g.name, g.description, *g.services),
                          metadata={"city_id": g.city.id})


def review_doc(r: Review) -> SearchDocument:
    return SearchDocument(id=r.id, kind=SearchKind.REVIEW, text={r.lang: r.text} if r.text else {},
                          metadata={"target_type": r.target_type, "target_id": r.target_id, "rating": r.rating})
