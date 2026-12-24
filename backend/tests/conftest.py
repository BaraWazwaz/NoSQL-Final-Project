from __future__ import annotations

import warnings
from datetime import timedelta

import pytest

warnings.filterwarnings("ignore", message=".*httpx.*")

from fastapi.testclient import TestClient  # noqa: E402

from app.clock import FrozenClock  # noqa: E402
from app.config import Settings  # noqa: E402
from app.container import build_container  # noqa: E402
from app.main import create_app  # noqa: E402


class Api:
    """Tiny helper around TestClient: act as an account with `api.as_(id)`."""

    def __init__(self, client: TestClient, container, clock: FrozenClock):
        self.client, self.c, self.clock = client, container, clock

    def as_(self, account_id: str | None) -> dict:
        return {"X-Account-Id": account_id} if account_id else {}

    def account(self, role: str, name: str, **extra) -> str:
        from app.models.entities import AccountIn
        body = AccountIn(role=role, name={"en": name}, email=f"{name.lower().replace(' ', '.')}@t.example", **extra)
        from app.models.entities import Account
        acc = Account(**body.model_dump(), id=f"acc-{name.lower().replace(' ', '-')}")
        self.c.accounts.repo.save(acc)
        self.c.accounts.reindex(acc)
        return acc.id

    def book(self, who: str, listing_id: str, units: int = 1, key: str | None = None, **extra):
        body = {"listing_type": "TOUR", "listing_id": listing_id, "units": units, **extra}
        return self.client.post("/bookings", json=body, headers={**self.as_(who), "Idempotency-Key": key or f"key-{who}-{listing_id}-{units}"})


@pytest.fixture()
def api():
    clock = FrozenClock()
    container = build_container(Settings(), clock=clock)
    with TestClient(create_app(container)) as client:
        yield Api(client, container, clock)


@pytest.fixture()
def world(api):
    """Admin, desk, analytic, 2 guides, 8 visitors, a city, two sites, one tour (capacity 5) 10 days away, one guesthouse."""
    w = api
    w.admin = w.account("ADMIN", "Admin One")
    w.desk = w.account("DESK", "Desk One")
    w.analytic = w.account("ANALYTIC", "Analytic One")
    w.guide = w.account("GUIDE", "Guide One")
    w.guide2 = w.account("GUIDE", "Guide Two")
    w.visitors = [w.account("VISITOR", f"Visitor {i}") for i in range(8)]
    H = w.as_(w.desk)
    city = w.client.post("/cities", json={"name": {"en": "Bethlehem"}, "location": {"lat": 31.70, "lng": 35.20}}, headers=H).json()
    w.city = city["id"]
    def site_body(name, lat, lng, nearby_sites=(), nearby_guesthouses=()):
        return {"name": {"en": name}, "description": {"en": f"{name} description"}, "location": {"lat": lat, "lng": lng},
                "city_id": w.city, "nearby_site_ids": list(nearby_sites), "nearby_guesthouse_ids": list(nearby_guesthouses)}

    w.site_body = site_body
    w.site1 = w.client.post("/sites", headers=H, json=site_body("Church", 31.7041, 35.2074)).json()["id"]
    w.site2 = w.client.post("/sites", headers=H, json=site_body("Fortress", 31.6657, 35.2411, [w.site1])).json()["id"]
    start = w.clock.now() + timedelta(days=10)
    w.tour = w.client.post("/tours", headers=H, json={
        "title": {"en": "Bethlehem tour"}, "description": {"en": "A tour"}, "guide_id": w.guide, "site_ids": [w.site1, w.site2],
        "starts_at": start.isoformat(), "ends_at": (start + timedelta(hours=5)).isoformat(), "capacity": 5, "price_per_person": 100}).json()["id"]
    w.house = w.client.post("/guesthouses", headers=H, json={
        "name": {"en": "House"}, "description": {"en": "A house"}, "location": {"lat": 31.704, "lng": 35.226}, "city_id": w.city,
        "nearby_site_ids": [w.site1, w.site2],
        "contacts": [{"line_name": "Reception", "contact_method": "phone", "contact_address": "+970"}],
        "room_types": [{"id": "dbl", "name": {"en": "Double"}, "persons_per_room": 2, "rooms_total": 2, "price_per_night": 200}]}).json()["id"]
    # the desk lists the new site and the guesthouse as nearby the first site (embedded by hand, not calculated)
    w.client.put(f"/sites/{w.site1}", headers=H, json=site_body("Church", 31.7041, 35.2074, [w.site2], [w.house]))
    return w
