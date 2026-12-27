"""API tests run the real services on the mock repositories. A teammate's repositories are checked by tests/contract."""

from __future__ import annotations

import warnings
from datetime import datetime, timedelta
from typing import Any

import pytest

warnings.filterwarnings("ignore", message=".*httpx.*")

from fastapi.testclient import TestClient  # noqa: E402

from app.clock import FrozenClock  # noqa: E402
from app.config import Settings  # noqa: E402
from app.app_services import AppServices, build_app_services  # noqa: E402
from app.main import create_app  # noqa: E402
from app.models.common import LocalizedText  # noqa: E402
from app.models.entities import Account, Admin, Analyst, Desk, Guide, Visitor  # noqa: E402
from app.repositories.abstract import Repositories  # noqa: E402
from app.repositories.mock import mock_repositories  # noqa: E402


class Api:
    """The test client plus the ids of the sample world (see the `world` fixture)."""

    admin: str
    desk: str
    analyst: str
    guide: str
    guide2: str
    visitors: list[str]
    site: str
    site2: str
    house: str
    room: str
    room2: str

    def __init__(self, client: TestClient, container: AppServices, clock: FrozenClock):
        self.client, self.c, self.clock, self.n = client, container, clock, 0

    def h(self, who: str, **extra: str) -> dict[str, str]:
        return {"X-Account-Id": who, **extra}

    def account(self, kind: type[Account], name: str) -> str:
        slug = name.lower().replace(" ", "-")
        self.c.context.repositories.accounts.insert_or_replace(
            kind(id=f"acc-{slug}", name=LocalizedText(en=name), email=f"{slug}@test.example")
        )  # type: ignore[call-arg]
        return f"acc-{slug}"

    def book(self, who: str, listing_id: str, key: str | None = None, **extra: Any):
        """Reserve a tour seat (or whatever `extra` says: listing_type, room_id, arrival, departure)."""
        self.n += 1
        headers = self.h(who, **{"Idempotency-Key": key or f"key-{self.n:04d}-{who}"})
        if extra.get("listing_type") == "GUESTHOUSE":
            params = {k: v for k, v in extra.items() if k in ("arrival", "departure")}
            return self.client.post(
                f"/guesthouses/{listing_id}/rooms/{extra['room_id']}/bookings", params=params, headers=headers
            )
        return self.client.post(f"/tours/{listing_id}/bookings", headers=headers)

    def stay(self, who: str, room: str | None = None, days_ahead: int = 5, nights: int = 2, key: str | None = None):
        arrival = self.clock.now() + timedelta(days=days_ahead)
        return self.book(
            who,
            self.house,
            key,
            listing_type="GUESTHOUSE",
            room_id=room or self.room,
            arrival=arrival.isoformat(),
            departure=(arrival + timedelta(days=nights)).isoformat(),
        )

    def tour_body(
        self, days: int = 10, capacity: int = 5, price: int = 100, sites: list[str] | None = None
    ) -> dict[str, Any]:
        start = self.clock.now() + timedelta(days=days)
        return {
            "title_en": "Walk",
            "description_en": "A walk",
            "site_ids": sites or [self.site],
            "starts_at": start.isoformat(),
            "ends_at": (start + timedelta(hours=4)).isoformat(),
            "capacity": capacity,
            "price_per_person": price,
        }

    def make_tour(self, guide: str | None = None, **kw: Any) -> str:
        r = self.client.post("/tours", data=self.tour_body(**kw), headers=self.h(guide or self.guide))
        assert r.status_code == 201, r.text
        return r.json()["id"]

    def pay(self, booking_id: str, who: str):
        return self.client.post(f"/bookings/{booking_id}/pay", headers=self.h(who))

    def room_body(self, name: str = "Olive Room", persons: int = 2, price: int = 200) -> dict[str, Any]:
        first = (self.clock.now() + timedelta(days=1)).date()
        return {
            "name_en": name,
            "description_en": "Quiet room",
            "persons_per_room": persons,
            "price_per_night": price,
            "available_from": first.isoformat(),
            "available_to": (first + timedelta(days=60)).isoformat(),
        }


@pytest.fixture()
def repositories() -> Repositories:
    return mock_repositories()


@pytest.fixture()
def api(repositories: Repositories):
    clock = FrozenClock()
    container = build_app_services(repositories, Settings(seed_on_start=False), clock=clock)
    with TestClient(create_app(container)) as client:
        yield Api(client, container, clock)


@pytest.fixture()
def world(api: Api) -> Api:
    """admin, desk, analyst, two guides, six visitors, two sites (the second lists the first as nearby),
    one guesthouse with two rooms (free from tomorrow for 60 nights)."""
    w = api
    w.admin, w.desk, w.analyst = (
        w.account(Admin, "Admin One"),
        w.account(Desk, "Desk One"),
        w.account(Analyst, "Analyst One"),
    )
    w.guide, w.guide2 = w.account(Guide, "Guide One"), w.account(Guide, "Guide Two")
    w.visitors = [w.account(Visitor, f"Visitor {i}") for i in range(6)]
    H = w.h(w.admin)

    def site(name_en: str, name_ar: str, desc: str, **extra: Any) -> str:
        r = w.client.post(
            "/sites",
            data={
                "name_en": name_en,
                "name_ar": name_ar,
                "description_en": desc,
                "city": "Bethlehem / بيت لحم",
                "lat": 31.7,
                "lng": 35.2,
                **extra,
            },
            headers=H,
        )
        assert r.status_code == 201, r.text
        return r.json()["id"]

    w.site = site("Church of the Nativity", "كنيسة المهد", "An ancient church")
    w.site2 = site("Herodion", "الهيروديون", "A hilltop fortress", nearby_site_ids=[w.site])
    r = w.client.post(
        "/guesthouses",
        data={
            "name_en": "Olive House",
            "description_en": "Stone house with olive garden",
            "city": "Bethlehem / بيت لحم",
            "lat": 31.7,
            "lng": 35.2,
            "nearby_site_ids": [w.site],
        },
        headers=H,
    )
    w.house = r.json()["id"]
    rooms = w.client.post(f"/guesthouses/{w.house}/rooms", data=w.room_body(), headers=H).json()["rooms"]
    rooms = w.client.post(f"/guesthouses/{w.house}/rooms", data=w.room_body("Cedar Room", 4, 350), headers=H).json()[
        "rooms"
    ]
    w.room, w.room2 = rooms[0]["id"], rooms[1]["id"]
    return w


def free_nights(room: dict[str, Any]) -> int:
    """How many nights the ranges of a room (as the API shows it) cover."""
    return sum(
        (datetime.fromisoformat(r["end"]) - datetime.fromisoformat(r["start"])).days + 1
        for r in room["available_dates"]
    )
