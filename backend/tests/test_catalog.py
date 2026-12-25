from __future__ import annotations


def ids(r):
    return [x["id"] for x in r.json()["items"]]


def test_browse_sites_and_guesthouses(world):
    w = world
    H = w.h(w.visitors[0])
    assert sorted(ids(w.client.get("/sites", headers=H))) == sorted([w.site, w.site2])
    assert ids(w.client.get("/sites?sort=name&lang=en", headers=H)) == [w.site, w.site2]   # Church..., Herodion
    assert ids(w.client.get("/sites?sort=name&lang=ar", headers=H)) == [w.site2, w.site]   # الهيروديون before كنيسة
    assert len(ids(w.client.get("/sites?city=bethle", headers=H))) == 2  # a part of the name, either language
    assert len(ids(w.client.get("/sites?city=بيت", headers=H))) == 2
    assert ids(w.client.get("/sites?city=other", headers=H)) == []
    assert ids(w.client.get("/guesthouses?city=Bethlehem", headers=H)) == [w.house]
    assert w.client.get(f"/sites/{w.site}", headers=H).json()["city"]["name"]["en"] == "Bethlehem"
    assert w.client.get("/sites/nope", headers=H).status_code == 404


def test_semantic_search_stands_in_for_the_vector_database(world):
    w = world
    H = w.h(w.visitors[0])
    assert ids(w.client.get("/sites/search?q=fortress", headers=H)) == [w.site2]
    assert ids(w.client.get("/guesthouses/search?q=olive", headers=H)) == [w.house]
    assert ids(w.client.get("/sites/search?q=olive", headers=H)) == []  # a guesthouse is not a site


def test_site_page_has_everything_and_is_cached(world):
    w = world
    w.client.patch(f"/accounts/{w.guide}", data={"expertise_site_ids": [w.site]}, headers=w.h(w.guide))
    t = w.make_tour()
    page = w.client.get(f"/sites/{w.site}/page", headers=w.h(w.visitors[0])).json()
    assert page["site"]["nearby_guesthouses"] == [] and [g["id"] for g in page["guides"]] == [w.guide]
    assert [x["id"] for x in page["current_tours"]] == [t] and page["reviews"] == [] and page["cached"] is False
    assert w.client.get(f"/sites/{w.site}/page", headers=w.h(w.visitors[0])).json()["cached"] is True
    w.make_tour()  # a write drops the cached catalogue
    again = w.client.get(f"/sites/{w.site}/page", headers=w.h(w.visitors[0])).json()
    assert (again["cached"], len(again["current_tours"])) == (False, 2)


def test_guesthouse_detail_shows_rooms_nearby_and_rating(world):
    w = world
    g = w.client.get(f"/guesthouses/{w.house}", headers=w.h(w.visitors[0])).json()
    assert g["room_types"][0]["id"] == "double" and g["nearby_sites"][0]["id"] == w.site and g["rating"] == {"count": 0, "average": None}


def test_nearby_copies_follow_renames_and_deletes(world):
    w = world
    H = w.h(w.admin)
    body = {"name_en": "Nativity Church", "description_en": "An ancient church", "lat": 31.7, "lng": 35.2, "city_id": w.city}
    assert w.client.put(f"/sites/{w.site}", data=body, headers=H).status_code == 200
    near = w.client.get(f"/sites/{w.site2}", headers=H).json()["nearby_sites"]
    assert near[0]["name"]["en"] == "Nativity Church"
    assert w.client.get(f"/guesthouses/{w.house}", headers=H).json()["nearby_sites"][0]["name"]["en"] == "Nativity Church"
    t = w.make_tour()
    assert w.client.get(f"/tours/{t}", headers=H).json()["sites"][0]["name"]["en"] == "Nativity Church"
    assert w.client.delete(f"/sites/{w.site}", headers=H).status_code == 409  # a tour uses it
    w.client.post(f"/tours/{t}/cancel", headers=w.h(w.guide))
    w.client.patch(f"/accounts/{w.guide}", data={"expertise_site_ids": [w.site2]}, headers=w.h(w.guide))
    assert w.client.delete(f"/sites/{w.site2}", headers=H).status_code == 204
    assert w.client.get(f"/guesthouses/{w.house}", headers=H).json()["nearby_sites"][0]["id"] == w.site


def test_cities_are_for_the_admin_only(world):
    w = world
    H = w.h(w.admin)
    for who in (w.visitors[0], w.guide, w.desk):
        assert w.client.get("/cities", headers=w.h(who)).status_code == 403
    assert len(w.client.get("/cities", headers=H).json()["items"]) == 1
    assert w.client.get(f"/cities/{w.city}", headers=H).json()["name"]["en"] == "Bethlehem"
    assert w.client.put(f"/cities/{w.city}", data={"name_en": "Beit Lahm", "lat": 1, "lng": 1}, headers=H).status_code == 200
    assert w.client.get(f"/sites/{w.site}", headers=H).json()["city"]["name"]["en"] == "Beit Lahm"
    assert w.client.delete(f"/cities/{w.city}", headers=H).status_code == 409  # sites still use it
    site = {"name_en": "x", "description_en": "y", "lat": 1, "lng": 1}
    assert w.client.post("/sites", data={**site, "city_id": "nope"}, headers=H).status_code == 422
    assert w.client.post("/sites", data={"name_en": "x", "lat": 1, "lng": 1, "city_id": w.city}, headers=H).status_code == 422  # no description


def test_only_the_admin_edits_the_catalog(world):
    w = world
    site = {"name_en": "x", "description_en": "y", "lat": 1, "lng": 1, "city_id": w.city}
    for who in (w.visitors[0], w.guide, w.desk, w.analytic):
        H = w.h(who)
        assert w.client.post("/sites", data=site, headers=H).status_code == 403
        assert w.client.delete(f"/sites/{w.site2}", headers=H).status_code == 403
        assert w.client.post("/cities", data={"name_en": "x", "lat": 1, "lng": 1}, headers=H).status_code == 403
        assert w.client.post(f"/guesthouses/{w.house}/contacts", data={"line_name": "a", "contact_method": "phone", "contact_address": "1"}, headers=H).status_code == 403
    assert w.client.post("/sites", data=site, headers=w.h(w.admin)).status_code == 201


def test_guesthouse_rooms_and_contacts_have_their_own_calls(world):
    w = world
    H = w.h(w.admin)
    g = w.client.post(f"/guesthouses/{w.house}/contacts", data={"line_name": "Reception", "contact_method": "phone", "contact_address": "+970"}, headers=H).json()
    assert g["contacts"][0]["line_name"] == "Reception"
    g = w.client.post(f"/guesthouses/{w.house}/room-types", data={"name_en": "Family", "persons_per_room": 4, "rooms_total": 1, "price_per_night": 400}, headers=H).json()
    assert [r["name"]["en"] for r in g["room_types"]] == ["Double", "Family"] and g["room_types"][1]["id"].startswith("room_")
    assert w.client.post(f"/guesthouses/{w.house}/room-types", data={"id": "double", "name_en": "Again", "persons_per_room": 1, "rooms_total": 1,
                                                                      "price_per_night": 1}, headers=H).status_code == 409
    g = w.client.put(f"/guesthouses/{w.house}/room-types/double", data={"name_en": "Double+", "persons_per_room": 2, "rooms_total": 3, "price_per_night": 250}, headers=H).json()
    assert g["room_types"][0]["rooms_total"] == 3
    # editing the main details keeps rooms and contacts
    main = {"name_en": "Olive House 2", "description_en": "d", "lat": 1, "lng": 1, "city_id": w.city}
    g = w.client.put(f"/guesthouses/{w.house}", data=main, headers=H).json()
    assert (len(g["room_types"]), len(g["contacts"])) == (2, 1)
    assert w.client.delete(f"/guesthouses/{w.house}/contacts/0", headers=H).json()["contacts"] == []
    assert w.client.delete(f"/guesthouses/{w.house}/contacts/5", headers=H).status_code == 404
    assert len(w.client.delete(f"/guesthouses/{w.house}/room-types/double", headers=H).json()["room_types"]) == 1
