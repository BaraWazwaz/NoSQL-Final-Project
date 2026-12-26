"""The guides and visitors of the sample dataset."""
from __future__ import annotations

from ..models.entities import Guide, Site, Visitor
from ..repositories.abstract import Repositories
from ..services.references import site_ref
from . import data as D
from .places import photo


def save_guides(r: Repositories, sites: dict[str, Site]) -> dict[str, Guide]:
    """Writes every guide, each with the sites they know."""
    guides = {}
    for id_, name, email, _langs, expertise, bio in D.GUIDES:
        guides[id_] = Guide(id=id_, name=name, email=email, bio=bio, pfp=photo("people", id_), expertise=[site_ref(sites[s]) for s in expertise])
        r.accounts.save(guides[id_])
    return guides


def save_visitors(r: Repositories) -> dict[str, Visitor]:
    """Writes every visitor."""
    visitors = {}
    for id_, name, email, _locale, interests in D.VISITORS:
        visitors[id_] = Visitor(id=id_, name=name, email=email, pfp=photo("people", id_), interests=interests)
        r.accounts.save(visitors[id_])
    return visitors
