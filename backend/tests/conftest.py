"""API tests run the real services on the mock repositories. A teammate's repositories are checked by tests/contract."""
from __future__ import annotations

import warnings

import pytest

warnings.filterwarnings("ignore", message=".*httpx.*")

from fastapi.testclient import TestClient  # noqa: E402

from app.clock import FrozenClock  # noqa: E402
from app.config import Settings  # noqa: E402
from app.container import build_container  # noqa: E402
from app.main import create_app  # noqa: E402
from app.models.entities import Account  # noqa: E402
from app.repositories.mock import mock_repositories  # noqa: E402


class Api:
    def __init__(self, client, container, clock):
        self.client, self.c, self.clock, self.n = client, container, clock, 0

    def h(self, who: str, **extra) -> dict:
        return {"X-Account-Id": who, **extra}

    def account(self, role: str, name: str, **extra) -> str:
        acc = Account(id=f"acc-{name.lower().replace(' ', '-')}", role=role, name={"en": name}, email=f"{name.lower().replace(' ', '.')}@t.example", **extra)
        self.c.ctx.r.accounts.save(acc)
        return acc.id

    def book(self, who: str, listing_id: str, units: int = 1, key: str | None = None, **extra):
        self.n += 1
        body = {"listing_type": "TOUR", "listing_id": listing_id, "units": units, **extra}
        return self.client.post("/bookings", json=body, headers=self.h(who, **{"Idempotency-Key": key or f"key-{self.n:04d}-{who}"}))

    def tour_body(self, days=10, capacity=5, price=100, sites=None) -> dict:
        start = self.clock.now() + __import__("datetime").timedelta(days=days)
        end = start + __import__("datetime").timedelta(hours=4)
        return {"title": {"en": "Walk"}, "description": {"en": "A walk"}, "site_ids": sites or [self.site], "starts_at": start.isoformat(),
                "ends_at": end.isoformat(), "capacity": capacity, "price_per_person": price}

    def make_tour(self, guide=None, **kw) -> str:
        r = self.client.post("/tours", json=self.tour_body(**kw), headers=self.h(guide or self.guide))
        assert r.status_code == 201, r.text
        return r.json()["id"]

    def pay(self, booking_id: str, who: str):
        return self.client.post(f"/bookings/{booking_id}/pay", headers=self.h(who))


@pytest.fixture()
def repos():
    return mock_repositories()


@pytest.fixture()
def api(repos):
    clock = FrozenClock()
    container = build_container(repos, Settings(seed_on_start=False), clock=clock)
    with TestClient(create_app(container)) as client:
        yield Api(client, container, clock)


@pytest.fixture()
def world(api):
    """admin, desk, analytic, two guides, six visitors, a city, two sites (nearby each other), one guesthouse."""
    w = api
    w.admin, w.desk, w.analytic = w.account("ADMIN", "Admin One"), w.account("DESK", "Desk One"), w.account("ANALYTIC", "Analytic One")
    w.guide, w.guide2 = w.account("GUIDE", "Guide One"), w.account("GUIDE", "Guide Two")
    w.visitors = [w.account("VISITOR", f"Visitor {i}") for i in range(6)]
    H = w.h(w.desk)
    city = w.client.post("/cities", json={"name": {"en": "Bethlehem", "ar": "بيت لحم"}, "location": {"lat": 31.7, "lng": 35.2}}, headers=H).json()
    w.city = city["id"]
    site = lambda name, desc, **kw: w.client.post("/sites", json={"name": name, "description": desc, "city_id": w.city,  # noqa: E731
                                                                  "location": {"lat": 31.7, "lng": 35.2}, **kw}, headers=H).json()["id"]
    w.site = site({"en": "Church of the Nativity", "ar": "كنيسة المهد"}, {"en": "An ancient church"})
    w.site2 = site({"en": "Herodion", "ar": "الهيروديون"}, {"en": "A hilltop fortress"}, nearby_site_ids=[w.site])
    w.house = w.client.post("/guesthouses", json={
        "name": {"en": "Olive House"}, "description": {"en": "Stone house with olive garden"}, "city_id": w.city,
        "location": {"lat": 31.7, "lng": 35.2}, "nearby_site_ids": [w.site],
        "room_types": [{"id": "double", "name": {"en": "Double"}, "persons_per_room": 2, "rooms_total": 2, "price_per_night": 200}]},
        headers=H).json()["id"]
    return w
