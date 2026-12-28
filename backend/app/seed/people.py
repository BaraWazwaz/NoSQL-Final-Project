"""The guides and visitors of the sample dataset."""

from __future__ import annotations

from ..models.entities import Guide, Site, Visitor
from ..repositories.abstract import Repositories
from ..services.references import site_ref
from . import sample_data
from .places import photo


def save_guides(repositories: Repositories, sites: dict[str, Site]) -> dict[str, Guide]:
    """Writes every guide, each with the sites they know."""
    guides = {}
    for id_, name, email, _langs, expertise, bio in sample_data.GUIDES:
        guides[id_] = Guide(
            id=id_,
            name=name,
            email=email,
            bio=bio,
            pfp=photo("people", id_),
            expertise=[site_ref(sites[s]) for s in expertise],
        )
        repositories.accounts.insert_or_replace(guides[id_])
    return guides


def save_visitors(repositories: Repositories) -> dict[str, Visitor]:
    """Writes every visitor."""
    visitors = {}
    for id_, name, email, _locale, interests in sample_data.VISITORS:
        visitors[id_] = Visitor(id=id_, name=name, email=email, pfp=photo("people", id_), interests=interests)
        repositories.accounts.insert_or_replace(visitors[id_])
    return visitors
