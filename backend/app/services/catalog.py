"""Cities, sites, guesthouses and tours: the read-mostly catalogue.

Denormalisation (see docs/DESIGN.md): a site/guesthouse embeds its city and two
arrays of nearby sites / guesthouses. This service is the only writer and keeps those copies in sync.
"""
from __future__ import annotations

from datetime import datetime

from ..controllers.document_store import Filter
from ..errors import Conflict, Forbidden, Invalid
from ..models.common import GeoPoint
from ..models.entities import (
    Account, City, CityIn, CityRef, GuestHouse, GuestHouseIn, NearbyRef, Site, SiteIn, Tour, TourIn,
    TourSiteRef, TourView,
)
from ..models.enums import BookingStatus, Role, SearchKind, TourStatus
from . import indexing
from .base import CATALOG_PREFIX, Ctx, Repo, has_role, new_id
from .geo import distance_km

NEARBY_RADIUS_KM = 30.0
NEARBY_MAX = 5


class CatalogService:
    def __init__(self, ctx: Ctx):
        self.ctx = ctx
        self.cities = Repo(ctx, "cities", City)
        self.sites = Repo(ctx, "sites", Site)
        self.guesthouses = Repo(ctx, "guesthouses", GuestHouse)
        self.tours = Repo(ctx, "tours", Tour)
        self.accounts = Repo(ctx, "accounts", Account)

    # ------------------------------------------------------------------ helpers
    @staticmethod
    def _city_ref(c: City) -> CityRef:
        return CityRef(id=c.id, name=c.name, region=c.region)

    def refresh_nearby(self) -> None:
        """Recompute both nearby arrays of every site and guesthouse.
        O(n^2) on purpose: the catalogue has dozens of entries, not millions."""
        sites, houses = self.sites.query(), self.guesthouses.query()
        points: list[tuple[str, str, GeoPoint, object]] = (
            [("site", s.id, s.location, s) for s in sites] + [("house", g.id, g.location, g) for g in houses]
        )
        for kind, id_, loc, entity in points:
            near: dict[str, list[NearbyRef]] = {"site": [], "house": []}
            for k2, id2, loc2, e2 in points:
                if id2 == id_:
                    continue
                d = distance_km(loc, loc2)
                if d <= NEARBY_RADIUS_KM:
                    near[k2].append(NearbyRef(id=id2, name=e2.name, distance_km=round(d, 1)))
            for lst in near.values():
                lst.sort(key=lambda n: n.distance_km)
            new_sites, new_houses = near["site"][:NEARBY_MAX], near["house"][:NEARBY_MAX]
            if entity.nearby_sites != new_sites or entity.nearby_guesthouses != new_houses:
                entity.nearby_sites, entity.nearby_guesthouses = new_sites, new_houses
                (self.sites if kind == "site" else self.guesthouses).save(entity)

    # ------------------------------------------------------------------- cities
    def create_city(self, data: CityIn, actor: Account) -> City:
        city = self.cities.save(City(**data.model_dump(), id=new_id("city"), metadata=self.ctx.new_metadata(actor.id)))
        return city

    def update_city(self, id: str, data: CityIn) -> City:
        city = self.cities.get(id)
        city = self.ctx.touched(City.model_validate({**city.model_dump(), **data.model_dump()}))
        self.cities.save(city)
        ref = self._city_ref(city)
        for repo in (self.sites, self.guesthouses):  # keep embedded copies in sync
            for entity in repo.query(Filter("city.id", "==", id)):
                entity.city = ref
                repo.save(self.ctx.touched(entity))
        self.ctx.invalidate()
        return city

    def delete_city(self, id: str) -> None:
        self.cities.get(id)
        if self.sites.query(Filter("city.id", "==", id), limit=1) or self.guesthouses.query(Filter("city.id", "==", id), limit=1):
            raise Conflict("City still has sites or guesthouses")
        self.cities.delete(id)

    # -------------------------------------------------------------------- sites
    def create_site(self, data: SiteIn, actor: Account) -> Site:
        city = self.cities.get(data.city_id) if self.cities.find(data.city_id) else self._bad_city(data.city_id)
        body = data.model_dump(exclude={"city_id"})
        site = Site(**body, id=new_id("site"), city=self._city_ref(city), metadata=self.ctx.new_metadata(actor.id))
        self.sites.save(site)
        self.refresh_nearby()
        self.ctx.index([indexing.site_doc(site)])
        self.ctx.invalidate()
        return self.sites.get(site.id)

    def update_site(self, id: str, data: SiteIn) -> Site:
        site = self.sites.get(id)
        city = self.cities.find(data.city_id) or self._bad_city(data.city_id)
        updated = site.model_copy(update={**data.model_dump(exclude={"city_id"}), "city": self._city_ref(city)})
        updated = self.ctx.touched(Site.model_validate(updated.model_dump()))
        self.sites.save(updated)
        self.refresh_nearby()
        # names are embedded in tours and neighbours; refresh tour snapshots
        for t in self.tours.query(Filter("site_ids", "array-contains", id)):
            self._snapshot_tour(t)
            self.tours.save(t)
        self.ctx.index([indexing.site_doc(updated)])
        self.ctx.invalidate()
        return self.sites.get(id)

    def delete_site(self, id: str) -> None:
        self.sites.get(id)
        if self.tours.query(Filter("site_ids", "array-contains", id), limit=1):
            raise Conflict("Site is used by a tour")
        self.sites.delete(id)
        self.refresh_nearby()
        self.ctx.unindex(SearchKind.SITE, id)
        self.ctx.invalidate()

    def list_sites(self, city_id: str | None = None, category: str | None = None, limit: int = 100) -> list[Site]:
        filters = []
        if city_id:
            filters.append(Filter("city.id", "==", city_id))
        if category:
            filters.append(Filter("category", "==", category))
        return self.sites.query(*filters, limit=limit)

    @staticmethod
    def _bad_city(city_id: str):
        raise Invalid(f"Unknown city '{city_id}'")

    # -------------------------------------------------------------- guesthouses
    def create_guesthouse(self, data: GuestHouseIn, actor: Account) -> GuestHouse:
        city = self.cities.find(data.city_id) or self._bad_city(data.city_id)
        self._check_rooms(data)
        g = GuestHouse(**data.model_dump(exclude={"city_id"}), id=new_id("gh"), city=self._city_ref(city),
                       metadata=self.ctx.new_metadata(actor.id))
        self.guesthouses.save(g)
        self.refresh_nearby()
        self.ctx.index([indexing.guesthouse_doc(g)])
        self.ctx.invalidate()
        return self.guesthouses.get(g.id)

    def update_guesthouse(self, id: str, data: GuestHouseIn) -> GuestHouse:
        g = self.guesthouses.get(id)
        city = self.cities.find(data.city_id) or self._bad_city(data.city_id)
        self._check_rooms(data)
        updated = g.model_copy(update={**data.model_dump(exclude={"city_id"}), "city": self._city_ref(city)})
        updated = self.ctx.touched(GuestHouse.model_validate(updated.model_dump()))
        self.guesthouses.save(updated)
        self.refresh_nearby()
        self.ctx.index([indexing.guesthouse_doc(updated)])
        self.ctx.invalidate()
        return self.guesthouses.get(id)

    def delete_guesthouse(self, id: str) -> None:
        self.guesthouses.get(id)
        if self.ctx.store.query("bookings", [Filter("listing_id", "==", id)], limit=1):
            raise Conflict("Guesthouse has bookings")
        self.guesthouses.delete(id)
        self.refresh_nearby()
        self.ctx.unindex(SearchKind.GUESTHOUSE, id)
        self.ctx.invalidate()

    def list_guesthouses(self, city_id: str | None = None, limit: int = 100) -> list[GuestHouse]:
        filters = [Filter("city.id", "==", city_id)] if city_id else []
        return self.guesthouses.query(*filters, limit=limit)

    @staticmethod
    def _check_rooms(data: GuestHouseIn) -> None:
        ids = [r.id for r in data.room_types]
        if len(set(ids)) != len(ids):
            raise Invalid("room_types ids must be unique")

    # -------------------------------------------------------------------- tours
    def _snapshot_tour(self, tour: Tour) -> Tour:
        guide = self.accounts.find(tour.guide_id)
        if guide is None or guide.role != Role.GUIDE:
            raise Invalid(f"'{tour.guide_id}' is not a guide")
        sites = []
        for sid in tour.site_ids:
            s = self.sites.find(sid)
            if s is None:
                raise Invalid(f"Unknown site '{sid}'")
            sites.append(TourSiteRef(id=s.id, name=s.name))
        tour.guide_name, tour.sites = guide.name, sites
        return tour

    def create_tour(self, data: TourIn, actor: Account) -> Tour:
        if data.starts_at <= self.ctx.now():
            raise Invalid("A tour must start in the future")
        tour = Tour(**data.model_dump(), id=new_id("tour"), metadata=self.ctx.new_metadata(actor.id))
        self._snapshot_tour(tour)
        self.tours.save(tour)
        self.ctx.index([indexing.tour_doc(tour)])
        self.ctx.invalidate()
        return tour

    def update_tour(self, id: str, data: TourIn) -> Tour:
        tour = self.tours.get(id)
        if tour.status == TourStatus.CANCELLED:
            raise Conflict("Tour is cancelled")
        booked = self.occupied(tour)
        if booked and (data.starts_at != tour.starts_at or data.ends_at != tour.ends_at):
            raise Conflict("Cannot move a tour that already has bookings; cancel it and create another")
        if data.capacity < booked:
            raise Conflict(f"Capacity cannot go below the {booked} seats already taken")
        updated = tour.model_copy(update=data.model_dump())
        updated = Tour.model_validate(updated.model_dump())
        self._snapshot_tour(updated)
        self.tours.save(self.ctx.touched(updated))
        self.ctx.index([indexing.tour_doc(updated)])
        self.ctx.invalidate()
        return updated

    def occupied(self, tour: Tour) -> int:
        return self.ctx.store.occupied_units(
            listing_type="TOUR", listing_id=tour.id, room_type_id=None,
            window_start=tour.starts_at, window_end=tour.ends_at, now=self.ctx.now(),
        )

    def view(self, tour: Tour) -> TourView:
        left = 0 if tour.status == TourStatus.CANCELLED else max(tour.capacity - self.occupied(tour), 0)
        return TourView(**tour.model_dump(), seats_left=left)

    def list_tours(
        self, site_id: str | None = None, guide_id: str | None = None, upcoming: bool = False,
        status: TourStatus | None = None, limit: int = 100,
    ) -> list[Tour]:
        filters = []
        if site_id:
            filters.append(Filter("site_ids", "array-contains", site_id))
        if guide_id:
            filters.append(Filter("guide_id", "==", guide_id))
        if status:
            filters.append(Filter("status", "==", status.value))
        tours = self.tours.query(*filters)
        if upcoming:
            now = self.ctx.now()
            tours = [t for t in tours if t.starts_at > now]
        tours.sort(key=lambda t: t.starts_at)
        return tours[:limit]

    def require_guide_of(self, tour: Tour, actor: Account) -> None:
        if not (has_role(actor, Role.DESK) or (actor.role == Role.GUIDE and actor.id == tour.guide_id)):
            raise Forbidden("Only the tour's guide or the desk can do this")
