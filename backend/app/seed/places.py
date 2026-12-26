"""The sites and guesthouses (with their rooms and nearby places) of the sample dataset."""
from __future__ import annotations

from datetime import datetime, timedelta

from ..container import Container
from ..models.common import GeoPoint, PhotoMeta
from ..models.entities import Contact, GuestHouse, Room, Site
from ..models.enums import ContactMethod, SearchKind
from ..repositories.abstract import Repositories
from ..services.base import night_range
from ..services.references import nearby_ref
from ..services.sites import index_text
from . import data as D

LINES = {"Reception": "الاستقبال", "Bookings": "الحجوزات", "WhatsApp": "واتساب"}


def photo(kind: str, id: str) -> PhotoMeta:
    """A placeholder photo; the sample data has no real pictures."""
    return PhotoMeta(url=f"https://images.example/{kind}/{id}.jpg", width=1600, height=900)


def numbered(name, n: int):
    """`Double room` + 3 -> `Double room 3`, in both languages."""
    return D.L(f"{name.ar} {n}", f"{name.en} {n}")


def save_sites(r: Repositories) -> None:
    """Writes every site of the dataset."""
    for id_, city, lat, lng, name, desc in D.SITES:
        r.sites.save(Site(id=id_, name=name, description=desc, location=GeoPoint(lat=lat, lng=lng), city=D.CITIES[city], photos=[photo("sites", id_)]))


def save_guesthouses(r: Repositories, now: datetime) -> None:
    """Writes every guesthouse of the dataset with its rooms, which are free from tomorrow on."""
    free = night_range((now + timedelta(days=1)).date(), (now + timedelta(days=240)).date())
    for id_, city, lat, lng, name, desc, services, contacts, kinds in D.GUESTHOUSES:
        rooms = [
            Room(id=f"{id_}-{k[0]}-{n}", name=numbered(k[1], n), description=k[1], persons_per_room=k[2], price_per_night=k[4],
                 available_dates=list(free), photos=[photo("rooms", f"{id_}-{k[0]}")])
            for k in kinds for n in range(1, k[3] + 1)
        ]
        lines = [Contact(line_name=D.L(LINES[line], line), contact_method=ContactMethod(method.upper()), contact_address=address)
                 for line, method, address in contacts]
        r.guesthouses.save(GuestHouse(id=id_, name=name, description=desc, location=GeoPoint(lat=lat, lng=lng), city=D.CITIES[city],
                                      services=services, contacts=lines, rooms=rooms, photos=[photo("guesthouses", id_)]))


def link_nearby(r: Repositories) -> None:
    """Gives every place its nearby sites and guesthouses. A second pass, because every id must exist first."""
    for id_, (site_ids, house_ids) in D.NEARBY.items():
        place = r.sites.get(id_) or r.guesthouses.get(id_)
        assert place, id_
        place.nearby_sites = [nearby_ref(s) for s in r.sites.get_many(site_ids)]
        place.nearby_guesthouses = [nearby_ref(g) for g in r.guesthouses.get_many(house_ids)]
        (r.sites if isinstance(place, Site) else r.guesthouses).save(place)  # type: ignore[arg-type]


def index_places(c: Container) -> None:
    """Puts every stored place in the search index (again)."""
    r = c.ctx.r
    for s in r.sites.list(None, None, 1000, 0):
        r.search.index(SearchKind.SITE, s.id, index_text(s))
    for g in r.guesthouses.list(None, None, 1000, 0):
        r.search.index(SearchKind.GUESTHOUSE, g.id, index_text(g))
