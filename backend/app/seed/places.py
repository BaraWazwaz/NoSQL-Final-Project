"""The sites and guesthouses (with their rooms and nearby places) of the sample dataset."""

from __future__ import annotations

from datetime import datetime, timedelta

from ..app_services import AppServices
from ..models.common import GeoPoint, PhotoMeta
from ..models.date_ranges import to_ranges
from ..models.entities import Contact, GuestHouse, Room, Site
from ..models.enums import ContactMethod, SearchKind
from ..repositories.abstract import Repositories
from ..services.helpers import nights_between
from ..services.references import nearby_ref
from ..services.sites import index_text
from . import sample_data
from .images import gallery

LINES = {"Reception": "الاستقبال", "Bookings": "الحجوزات", "WhatsApp": "واتساب"}


def photo(kind: str, id: str) -> PhotoMeta:
    """A placeholder address for a profile picture (made-up host: the frontend shows initials instead)."""
    return PhotoMeta(url=f"https://images.example/{kind}/{id}.jpg", width=1600, height=900)


def numbered(name, n: int):
    """`Double room` + 3 -> `Double room 3`, in both languages."""
    return sample_data.localized(f"{name.ar} {n}", f"{name.en} {n}")


def save_sites(repositories: Repositories) -> None:
    """Writes every site of the dataset."""
    for id_, city, lat, lng, name, desc in sample_data.SITES:
        repositories.sites.insert_or_replace(
            Site(
                id=id_,
                name=name,
                description=desc,
                location=GeoPoint(lat=lat, lng=lng),
                city=sample_data.CITIES[city],
                photos=gallery(f"sites/{id_}"),
            )
        )


def save_guesthouses(repositories: Repositories, now: datetime) -> None:
    """Writes every guesthouse of the dataset with its rooms, which are free from tomorrow on."""
    free = nights_between((now + timedelta(days=1)).date(), (now + timedelta(days=240)).date())
    for id_, city, lat, lng, name, desc, services, contacts, kinds in sample_data.GUESTHOUSES:
        rooms = [
            Room(
                id=f"{id_}-{k[0]}-{n}",
                name=numbered(k[1], n),
                description=k[1],
                persons_per_room=k[2],
                price_per_night=k[4],
                available_dates=to_ranges(free),
                photos=gallery(f"rooms/{id_}-{k[0]}", rooms=True, count=2),
            )
            for k in kinds
            for n in range(1, k[3] + 1)
        ]
        lines = [
            Contact(
                line_name=sample_data.localized(LINES[line], line),
                contact_method=ContactMethod(method.upper()),
                contact_address=address,
            )
            for line, method, address in contacts
        ]
        repositories.guesthouses.insert_or_replace(
            GuestHouse(
                id=id_,
                name=name,
                description=desc,
                location=GeoPoint(lat=lat, lng=lng),
                city=sample_data.CITIES[city],
                services=services,
                contacts=lines,
                rooms=rooms,
                photos=gallery(f"guesthouses/{id_}"),
            )
        )


def link_nearby(repositories: Repositories) -> None:
    """Gives every place its nearby sites and guesthouses. A second pass, because every id must exist first."""
    for id_, (site_ids, house_ids) in sample_data.NEARBY.items():
        place = repositories.sites.get(id_) or repositories.guesthouses.get(id_)
        assert place, id_
        place.nearby_sites = [nearby_ref(s) for s in repositories.sites.get_many_by_ids(site_ids)]
        place.nearby_guesthouses = [nearby_ref(g) for g in repositories.guesthouses.get_many_by_ids(house_ids)]
        (repositories.sites if isinstance(place, Site) else repositories.guesthouses).insert_or_replace(place)  # type: ignore[arg-type]


def index_places(services: AppServices) -> None:
    """Puts every stored place in the search index (again)."""
    repositories = services.context.repositories
    for s in repositories.sites.list_by_city(None):
        repositories.search.index(SearchKind.SITE, s.id, index_text(s))
    for g in repositories.guesthouses.list_by_city(None):
        repositories.search.index(SearchKind.GUESTHOUSE, g.id, index_text(g))
