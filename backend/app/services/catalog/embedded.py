"""Embedded documents: nearby sites and guesthouses are copied *into* each site and guesthouse.

The desk picks them by hand when saving a site or guesthouse. This class turns ids into embedded
`NearbyRef` documents and keeps every copy correct when the thing copied is renamed, moved or deleted.
(Embedded copies cannot be queried by id in Firestore, so the sync scans all sites and guesthouses;
there are dozens, not millions.)
"""
from __future__ import annotations

from ...errors import Invalid
from ...models.entities import GuestHouse, NearbyRef, Site
from ..base import Ctx, Repo


def ref_of(entity: Site | GuestHouse) -> NearbyRef:
    return NearbyRef(id=entity.id, name=entity.name, location=entity.location)


class EmbeddedRefs:
    def __init__(self, ctx: Ctx):
        self.sites = Repo(ctx, "sites", Site)
        self.guesthouses = Repo(ctx, "guesthouses", GuestHouse)

    def resolve(self, site_ids: list[str], guesthouse_ids: list[str], own_id: str | None = None) -> tuple[list[NearbyRef], list[NearbyRef]]:
        """Ids chosen by the desk -> embedded documents, in the order given, without duplicates or the entity itself."""
        def pick(repo: Repo, ids: list[str], what: str) -> list[NearbyRef]:
            out, seen = [], set()
            for i in ids:
                if i == own_id or i in seen:
                    continue
                seen.add(i)
                found = repo.find(i)
                if found is None:
                    raise Invalid(f"Unknown {what} '{i}'")
                out.append(ref_of(found))
            return out
        return pick(self.sites, site_ids, "site"), pick(self.guesthouses, guesthouse_ids, "guesthouse")

    # ---- keep the copies correct
    def _rewrite(self, attr: str, id: str, new: NearbyRef | None) -> None:
        for repo in (self.sites, self.guesthouses):
            for entity in repo.query():
                refs: list[NearbyRef] = getattr(entity, attr)
                if not any(r.id == id for r in refs):
                    continue
                setattr(entity, attr, [new if r.id == id and new else r for r in refs if not (r.id == id and new is None)])
                repo.save(entity)

    def site_changed(self, site: Site) -> None:
        self._rewrite("nearby_sites", site.id, ref_of(site))

    def site_deleted(self, id: str) -> None:
        self._rewrite("nearby_sites", id, None)

    def guesthouse_changed(self, house: GuestHouse) -> None:
        self._rewrite("nearby_guesthouses", house.id, ref_of(house))

    def guesthouse_deleted(self, id: str) -> None:
        self._rewrite("nearby_guesthouses", id, None)
