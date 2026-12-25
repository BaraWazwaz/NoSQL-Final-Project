from __future__ import annotations


def ids(r):
    return [x["id"] for x in r.json()["items"]]


def test_browse_sites_and_guesthouses(world):
    w = world
    H = w.h(w.visitors[0])
    assert sorted(ids(w.client.get("/sites", headers=H))) == sorted([w.site, w.site2])
    assert ids(w.client.get("/sites?sort=name&lang=en", headers=H)) == [w.site, w.site2]   # Church..., Herodion
    assert ids(w.client.get("/sites?sort=name&lang=ar", headers=H)) == [w.site2, w.site]   # الهيروديون before كنيسة
    assert ids(w.client.get(f"/sites?city_id={w.city}", headers=H)) != []
    assert ids(w.client.get("/sites?city_id=other", headers=H)) == []
    assert ids(w.client.get(f"/guesthouses?city_id={w.city}", headers=H)) == [w.house]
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
    w.client.patch(f"/accounts/{w.guide}", json={"expertise_site_ids": [w.site]}, headers=w.h(w.guide))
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
    H = w.h(w.desk)
    site = w.client.get(f"/sites/{w.site}", headers=H).json()
    body = {k: site[k] for k in ("name", "description", "location", "photos")} | {"city_id": w.city}
    body["name"] = {"en": "Nativity Church"}
    assert w.client.put(f"/sites/{w.site}", json=body, headers=H).status_code == 200
    near = w.client.get(f"/sites/{w.site2}", headers=H).json()["nearby_sites"]
    assert near[0]["name"]["en"] == "Nativity Church"
    assert w.client.get(f"/guesthouses/{w.house}", headers=H).json()["nearby_sites"][0]["name"]["en"] == "Nativity Church"
    t = w.make_tour()
    assert w.client.get(f"/tours/{t}", headers=H).json()["sites"][0]["name"]["en"] == "Nativity Church"
    assert w.client.delete(f"/sites/{w.site}", headers=H).status_code == 409  # a tour uses it
    w.client.post(f"/tours/{t}/cancel", headers=w.h(w.guide))
    w.client.patch(f"/accounts/{w.guide}", json={"expertise_site_ids": [w.site2]}, headers=w.h(w.guide))
    assert w.client.delete(f"/sites/{w.site2}", headers=H).status_code == 204
    assert w.client.get(f"/guesthouses/{w.house}", headers=H).json()["nearby_sites"][0]["id"] == w.site


def test_city_rename_and_delete_rules(world):
    w = world
    H = w.h(w.desk)
    assert w.client.put(f"/cities/{w.city}", json={"name": {"en": "Beit Lahm"}, "location": {"lat": 1, "lng": 1}}, headers=H).status_code == 200
    assert w.client.get(f"/sites/{w.site}", headers=H).json()["city"]["name"]["en"] == "Beit Lahm"
    assert w.client.delete(f"/cities/{w.city}", headers=H).status_code == 409
    assert w.client.post("/sites", json={"name": {"en": "x"}, "description": {"en": "y"}, "city_id": "nope",
                                         "location": {"lat": 1, "lng": 1}}, headers=H).status_code == 422
    assert w.client.post("/sites", json={"name": {"en": "x"}, "description": {"en": "y"}, "city_id": w.city, "category": "z",
                                         "location": {"lat": 1, "lng": 1}}, headers=H).status_code == 422  # unknown field


def test_only_the_desk_edits_the_catalog(world):
    w = world
    for who in (w.visitors[0], w.guide):
        assert w.client.delete(f"/sites/{w.site2}", headers=w.h(who)).status_code == 403
    assert w.client.delete(f"/sites/{w.site2}", headers=w.h(w.admin)).status_code in (204, 409)
