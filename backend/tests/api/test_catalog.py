from __future__ import annotations

from ..conftest import Api, free_nights


def ids(r):
    return [x["id"] for x in r.json()]


def test_browse_sites_and_guesthouses(world: Api):
    w = world
    H = w.h(w.visitors[0])
    assert sorted(ids(w.client.get("/sites", headers=H))) == sorted([w.site, w.site2])
    assert len(ids(w.client.get("/sites?city=bethle", headers=H))) == 2  # the start of a city word, either language
    assert len(ids(w.client.get("/sites?city=بيت", headers=H))) == 2
    assert ids(w.client.get("/sites?city=other", headers=H)) == []
    assert ids(w.client.get("/guesthouses?city=Bethlehem", headers=H)) == [w.house]
    assert w.client.get(f"/sites/{w.site}", headers=H).json()["city"] == "Bethlehem / بيت لحم"
    assert w.client.get("/sites/nope", headers=H).status_code == 404
    assert w.client.get("/cities", headers=H).status_code == 404  # cities are plain text now


def test_semantic_search_stands_in_for_the_vector_database(world: Api):
    w = world
    H = w.h(w.visitors[0])
    assert ids(w.client.get("/sites/search?q=fortress", headers=H)) == [w.site2]
    assert ids(w.client.get("/guesthouses/search?q=olive", headers=H)) == [w.house]
    assert ids(w.client.get("/sites/search?q=olive", headers=H)) == []  # a guesthouse is not a site
    city = w.client.get(f"/sites/{w.site2}", headers=H).json()["city"]
    assert w.site2 in ids(w.client.get("/sites/search", params={"q": city}, headers=H))  # the city counts too


def test_recommendations_follow_the_visitors_interests(world: Api):
    w = world
    me = w.visitors[0]
    for kind in ("sites", "guesthouses"):
        assert ids(w.client.get(f"/{kind}/recommended", headers=w.h(me))) == []  # no interests yet
        assert (
            w.client.get(f"/{kind}/recommended", headers=w.h(w.guide)).status_code == 403
        )  # only visitors have interests
    w.client.patch(f"/accounts/{me}", data={"interests": ["fortress", "olive"]}, headers=w.h(me))
    assert ids(w.client.get("/sites/recommended", headers=w.h(me))) == [w.site2]
    assert ids(w.client.get("/guesthouses/recommended", headers=w.h(me))) == [w.house]
    w.client.patch(f"/accounts/{me}", data={"interests": ["church"]}, headers=w.h(me))  # new interests count at once
    assert ids(w.client.get("/sites/recommended", headers=w.h(me))) == [w.site]


def test_site_page_has_everything_and_is_cached(world: Api):
    w = world
    w.client.patch(f"/accounts/{w.guide}", data={"expertise_site_ids": [w.site]}, headers=w.h(w.guide))
    t = w.make_tour()
    page = w.client.get(f"/sites/{w.site}/details", headers=w.h(w.visitors[0])).json()
    assert [g["id"] for g in page["guides"]] == [w.guide] and [x["id"] for x in page["upcoming_tours"]] == [t]
    assert page["reviews"] == [] and page["cached"] is False
    assert w.client.get(f"/sites/{w.site}/details", headers=w.h(w.visitors[0])).json()["cached"] is True
    w.make_tour()  # a write drops the cached catalogue
    again = w.client.get(f"/sites/{w.site}/details", headers=w.h(w.visitors[0])).json()
    assert (again["cached"], len(again["upcoming_tours"])) == (False, 2)


def test_guesthouse_detail_holds_rooms_nearby_and_rating(world: Api):
    w = world
    g = w.client.get(f"/guesthouses/{w.house}/details", headers=w.h(w.visitors[0])).json()
    assert [r["id"] for r in g["rooms"]] == [w.room, w.room2] and len(g["rooms"][0]["available_dates"]) == 1
    assert g["nearby_sites"][0]["id"] == w.site and g["rating"] == {"count": 0, "average": None}
    assert (
        w.client.get(f"/guesthouses/{w.house}/rooms", headers=w.h(w.visitors[0])).status_code == 405
    )  # rooms are read inside the guesthouse


def test_embedded_copies_follow_edits_and_deletes(world: Api):
    w = world
    H = w.h(w.admin)
    t = w.make_tour()
    w.client.patch(f"/accounts/{w.guide}", data={"expertise_site_ids": [w.site]}, headers=w.h(w.guide))
    b = w.book(w.visitors[0], t).json()
    assert w.c.context.repositories.sites.get(w.site).referenced_at  # type: ignore[union-attr]  # the site knows who embeds it
    assert "referenced_at" not in w.client.get(f"/sites/{w.site}", headers=H).json()
    body = {
        "name_en": "Nativity Church",
        "description_en": "An ancient church",
        "lat": 31.7,
        "lng": 35.2,
        "city": "Bethlehem / بيت لحم",
    }
    assert w.client.put(f"/sites/{w.site}", data=body, headers=H).status_code == 200
    assert w.client.get(f"/sites/{w.site2}", headers=H).json()["nearby_sites"][0]["name"]["en"] == "Nativity Church"
    assert (
        w.client.get(f"/guesthouses/{w.house}", headers=H).json()["nearby_sites"][0]["name"]["en"] == "Nativity Church"
    )
    assert w.client.get(f"/tours/{t}/details", headers=H).json()["sites"][0]["name"]["en"] == "Nativity Church"
    assert w.client.get(f"/guides/{w.guide}", headers=H).json()["expertise"][0]["name"]["en"] == "Nativity Church"
    # a visitor's rename reaches the tour's participants and the booking
    w.client.patch(f"/accounts/{w.visitors[0]}", data={"name_en": "Visitor Zero"}, headers=w.h(w.visitors[0]))
    assert w.client.get(f"/tours/{t}", headers=w.h(w.guide)).json()["participants"][0]["name"]["en"] == "Visitor Zero"
    assert w.client.get(f"/bookings/{b['id']}", headers=H).json()["visitor"]["name"]["en"] == "Visitor Zero"
    assert w.client.delete(f"/sites/{w.site}", headers=H).status_code == 409  # a tour uses it
    w.client.post(f"/tours/{t}/cancel", headers=w.h(w.guide))
    w.client.patch(f"/accounts/{w.guide}", data={"expertise_site_ids": [w.site2]}, headers=w.h(w.guide))
    assert w.client.delete(f"/sites/{w.site2}", headers=H).status_code == 204
    assert w.client.get(f"/guesthouses/{w.house}", headers=H).json()["nearby_sites"][0]["id"] == w.site
    assert w.client.get(f"/guides/{w.guide}", headers=H).json()["expertise"] == []


def test_only_the_admin_edits_the_catalog(world: Api):
    w = world
    site = {"name_en": "x", "description_en": "y", "lat": 1, "lng": 1, "city": "c"}
    for who in (w.visitors[0], w.guide, w.desk, w.analyst):
        H = w.h(who)
        assert w.client.post("/sites", data=site, headers=H).status_code == 403
        assert w.client.delete(f"/sites/{w.site2}", headers=H).status_code == 403
        assert w.client.post(f"/guesthouses/{w.house}/rooms", data=w.room_body(), headers=H).status_code == 403
        assert w.client.delete(f"/guesthouses/{w.house}/rooms/{w.room}", headers=H).status_code == 403
    assert w.client.post("/sites", data=site, headers=w.h(w.admin)).status_code == 201
    assert (
        w.client.post("/sites", data={**site, "description_en": ""}, headers=w.h(w.admin)).status_code == 422
    )  # no description


def test_admin_adds_edits_and_deletes_rooms_and_contacts(world: Api):
    w = world
    H = w.h(w.admin)
    contact = {
        "line_name_en": "Reception",
        "line_name_ar": "الاستقبال",
        "contact_method": "PHONE",
        "contact_address": "+970 2 274 0000",
    }
    g = w.client.post(f"/guesthouses/{w.house}/contacts", data=contact, headers=H).json()
    assert g["contacts"][0]["line_name"]["ar"] == "الاستقبال"
    g = w.client.put(
        f"/guesthouses/{w.house}/rooms/{w.room}", data={**w.room_body("Olive Room+", 3, 250)}, headers=H
    ).json()
    assert (g["rooms"][0]["name"]["en"], g["rooms"][0]["persons_per_room"], g["rooms"][0]["price_per_night"]) == (
        "Olive Room+",
        3,
        250,
    )
    # editing the main details keeps rooms and contacts
    main = {"name_en": "Olive House 2", "description_en": "d", "lat": 1, "lng": 1, "city": "Bethlehem"}
    g = w.client.put(f"/guesthouses/{w.house}", data=main, headers=H).json()
    assert (len(g["rooms"]), len(g["contacts"])) == (2, 1)
    # nights already booked stay taken when the room's dates are redefined
    w.stay(w.visitors[0])
    g = w.client.put(f"/guesthouses/{w.house}/rooms/{w.room}", data=w.room_body(), headers=H).json()
    assert free_nights(g["rooms"][0]) == 61 - 2
    assert (
        w.client.delete(f"/guesthouses/{w.house}/rooms/{w.room}", headers=H).status_code == 409
    )  # it has an active booking
    assert len(w.client.delete(f"/guesthouses/{w.house}/rooms/{w.room2}", headers=H).json()["rooms"]) == 1
    assert w.client.put(f"/guesthouses/{w.house}/rooms/nope", data=w.room_body(), headers=H).status_code == 404
    assert w.client.delete(f"/guesthouses/{w.house}/contacts/0", headers=H).json()["contacts"] == []
    assert w.client.delete(f"/guesthouses/{w.house}/contacts/5", headers=H).status_code == 404


def test_photo_upload(world: Api, tmp_path, monkeypatch):
    w = world
    monkeypatch.chdir(tmp_path)  # the mock stores files in ./media
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 20
    r = w.client.post("/photos", files={"file": ("a.png", png, "image/png")}, headers=w.h(w.admin))
    assert r.status_code == 200 and r.json()["url"].startswith("/media/")
    photo = w.client.get(r.json()["url"])  # no account: <img src> sends none
    assert photo.content == png and photo.headers["content-type"] == "image/png"
    (tmp_path / "secret.png").write_bytes(b"x")
    for name in ("0" * 32 + ".png", "..%5Csecret.png", "..%2Fsecret.png", "secret.png"):
        assert w.client.get(f"/media/{name}").status_code == 404
    assert (
        w.client.post("/photos", files={"file": ("a.txt", b"hi", "text/plain")}, headers=w.h(w.admin)).status_code
        == 422
    )
    assert w.client.post("/photos", files={"file": ("a.png", png, "image/png")}).status_code == 401


def test_only_the_uploader_or_the_staff_replace_or_delete_a_photo(world: Api, tmp_path, monkeypatch):
    w = world
    monkeypatch.chdir(tmp_path)
    png, jpg = b"\x89PNG\r\n\x1a\n" + b"0" * 20, b"\xff\xd8" + b"1" * 20
    url = w.client.post("/photos", files={"file": ("a.png", png, "image/png")}, headers=w.h(w.guide)).json()["url"]
    new = lambda who, body=b"\x89PNG" + b"2" * 9, kind="image/png": w.client.put(  # noqa: E731
        url, files={"file": ("a.png", body, kind)}, headers=w.h(who)
    )
    assert new(w.visitors[0]).status_code == 403 and w.client.delete(url, headers=w.h(w.visitors[0])).status_code == 403
    assert new(w.guide2).status_code == 403
    assert new(w.guide, jpg, "image/jpeg").status_code == 422  # same type only: the url ends in .png
    assert new(w.desk).status_code == 200 and w.client.get(url).content == b"\x89PNG" + b"2" * 9
    assert new(w.guide).status_code == 200  # still the guide's photo after the desk replaced it
    assert w.client.delete(url, headers=w.h(w.guide)).status_code == 204
    assert w.client.get(url).status_code == 404 and w.client.delete(url, headers=w.h(w.guide)).status_code == 404


def test_nothing_internal_or_private_reaches_the_wrong_reader(world: Api):
    w = world
    t = w.make_tour()
    w.book(w.visitors[0], t)
    w.client.patch(f"/accounts/{w.guide}", data={"expertise_site_ids": [w.site]}, headers=w.h(w.guide))
    V = w.h(w.visitors[1])
    bodies = [
        w.client.get(p, headers=V).text
        for p in (
            f"/sites/{w.site}",
            f"/sites/{w.site}/details",
            f"/tours/{t}",
            "/tours",
            f"/guesthouses/{w.house}",
            "/guesthouses",
            "/sites",
            f"/guides/{w.guide}",
            "/guides",
            "/bookings",
        )
    ]
    assert not any("referenced_at" in b for b in bodies)
    assert not any("@test.example" in b for b in bodies)  # no email of a guide in public pages
    assert "participants" not in w.client.get(f"/tours/{t}/details", headers=V).json()  # nobody else is named
    for who, ok in ((V, False), (w.h(w.guide2), False), (w.h(w.guide), True), (w.h(w.desk), True)):
        r = w.client.get(f"/tours/{t}/participants", headers=who)
        assert (r.status_code == 200 and len(r.json()) == 1) if ok else r.status_code == 403
        assert w.client.get(f"/tours/{t}", headers=who).status_code == (200 if ok else 403)
    assert "referenced_at" not in w.client.get("/accounts/me", headers=w.h(w.guide)).text


def test_a_site_edit_or_review_drops_its_cached_page(world: Api):
    w = world
    page = lambda: w.client.get(f"/sites/{w.site}/details", headers=w.h(w.visitors[0])).json()  # noqa: E731
    page()
    assert page()["cached"] is True
    body = {"name_en": "Renamed", "description_en": "d", "lat": 1, "lng": 1, "city": "c"}
    w.client.put(f"/sites/{w.site}", data=body, headers=w.h(w.admin))
    fresh = page()
    assert (fresh["cached"], fresh["site"]["name"]["en"]) == (False, "Renamed")
    assert page()["cached"] is True
    t = w.make_tour()
    b = w.book(w.visitors[0], t).json()
    w.pay(b["id"], w.visitors[0])
    w.client.post(f"/bookings/{b['id']}/attend", headers=w.h(w.guide))
    page()
    w.client.post(
        "/reviews",
        data={"booking_id": b["id"], "target_type": "SITE", "target_id": w.site, "rating": 5, "text": "Wonderful"},
        headers=w.h(w.visitors[0]),
    )
    assert len(page()["reviews"]) == 1


def test_lists_search_and_recommendations_answer_with_place_refs_only(world: Api):
    w = world
    H = w.h(w.visitors[0])
    w.client.patch(f"/accounts/{w.visitors[0]}", data={"interests": ["fortress"]}, headers=H)

    for url in (
        "/sites",
        "/guesthouses",
        "/sites/search?q=fortress",
        "/guesthouses/search?q=olive",
        "/sites/recommended",
    ):
        items = w.client.get(url, headers=H).json()

        assert items, url
        assert all(set(item) == {"id", "name", "city", "photo"} for item in items), url


def test_only_the_details_routes_count_a_view(world: Api):
    w = world
    H = w.h(w.visitors[0])
    views = lambda: w.client.get(  # noqa: E731
        f"/analytics/listings/GUESTHOUSE/{w.house}/totals", headers=w.h(w.analyst)
    ).json()["VIEW"]

    w.client.get(f"/guesthouses/{w.house}", headers=H)
    assert views() == 0

    w.client.get(f"/guesthouses/{w.house}/details", headers=H)
    assert views() == 1


def test_a_repeated_search_is_answered_from_the_cache(world: Api, monkeypatch):
    from app import monitor

    w = world
    search = w.c.context.repositories.search
    asked = []
    real = search.search
    monkeypatch.setattr(search, "search", lambda *args: asked.append(args) or real(*args))
    before = dict(monitor.cache)

    first = w.client.get("/sites/search", params={"q": "Nativity"}, headers=w.h(w.visitors[0])).json()
    again = w.client.get("/sites/search", params={"q": "  nativity "}, headers=w.h(w.visitors[1])).json()

    assert first and again == first
    assert len(asked) == 1
    assert monitor.cache["hits"] == before["hits"] + 1 and monitor.cache["misses"] == before["misses"] + 1
