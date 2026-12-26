"""Embedded copies and `referenced_at` (services/references.py)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.models.common import GeoPoint, LocalizedText, PhotoMeta
from app.models.entities import GuestHouse, Guide, GuideRef, NearbyRef, Site, SiteRef, Tour, VisitorRef
from app.repositories.mock import mock_repositories
from app.services.references import References, copies_of, rewrite, site_ref

L = lambda t: LocalizedText(en=t)  # noqa: E731
GEO = GeoPoint(lat=1, lng=1)
NOW = datetime(2026, 6, 1, tzinfo=timezone.utc)


def need(x):
    assert x is not None
    return x


def world():
    r = mock_repositories()
    r.sites.insert_or_replace(
        Site(id="s1", name=L("Old"), description=L("d"), location=GEO, city="c", photos=[PhotoMeta(url="/media/a.jpg")])
    )  # type: ignore[arg-type]
    r.accounts.insert_or_replace(Guide(id="g1", name=L("G"), email="g@test.example"))
    tour = Tour(
        id="t1",
        title=L("T"),
        description=L("d"),
        guide=GuideRef(id="g1", name=L("G")),
        sites=[SiteRef(id="s1", name=L("Old"))],
        starts_at=NOW,
        ends_at=NOW + timedelta(hours=1),
        capacity=3,
        price_per_person=1,
        participants=[VisitorRef(id="v1", name=L("V"))],
    )
    r.tours.insert_or_replace(tour)
    r.sites.insert_or_replace(
        need(r.sites.get("s1")).model_copy(update={"nearby_sites": [NearbyRef(id="s1", name=L("Old"))]})
    )  # a site listing itself, to test lists
    references = References(r)
    references.register("tours", tour)
    return r, references


def test_register_tells_the_sources_where_their_copies_are():
    r, _ = world()
    assert need(r.sites.get("s1")).referenced_at == ["tours/t1"]
    assert getattr(need(r.accounts.get("g1")), "referenced_at") == ["tours/t1"]


def test_propagate_rewrites_every_copy():
    r, references = world()
    site = need(r.sites.get("s1"))
    site.name = L("New")
    r.sites.insert_or_replace(site)
    references.propagate("sites", site)
    assert need(r.tours.get("t1")).sites[0].name.en == "New"


def test_rewrite_changes_only_the_fields_that_were_set():
    tour = Tour(
        id="t1",
        title=L("T"),
        description=L("d"),
        guide=GuideRef(id="g1", name=L("G")),
        sites=[SiteRef(id="s1", name=L("Old"), photo=PhotoMeta(url="/media/a.jpg"))],
        starts_at=NOW,
        ends_at=NOW,
        capacity=1,
        price_per_person=1,
    )
    assert rewrite(tour, [SiteRef(id="s1", name=L("New"))]) is True
    assert (tour.sites[0].name.en, tour.sites[0].photo) == (
        "New",
        PhotoMeta(url="/media/a.jpg"),
    )  # the photo was not part of the update
    assert rewrite(tour, [SiteRef(id="other", name=L("X"))]) is False


def test_copies_of_each_kind():
    site = Site(
        id="s1", name=L("S"), description=L("d"), location=GEO, city="c", photos=[PhotoMeta(url="/media/a.jpg")]
    )  # type: ignore[arg-type]
    assert [type(c) for c in copies_of(site)] == [SiteRef, NearbyRef] and site_ref(site).photo == site.photos[0]
    assert [
        type(c).__name__ for c in copies_of(GuestHouse(id="h", name=L("H"), description=L("d"), location=GEO, city="c"))
    ] == ["NearbyRef", "ListingRef"]  # type: ignore[arg-type]


def test_holders_skips_stale_paths_and_forget_removes_copies():
    r, references = world()
    r.sites.add_reference("s1", "tours/gone")  # a holder that no longer exists
    r.sites.add_reference("s1", "guesthouses/none")
    assert [(name, doc.id) for name, doc in references.holders("sites", "s1")] == [("tours", "t1")]
    references.forget("sites", "s1")
    assert need(r.tours.get("t1")).sites == []
