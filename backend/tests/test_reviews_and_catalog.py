from __future__ import annotations


def attended(world, who, units=1, key=None):
    b = world.book(who, world.tour, units, key=key).json()
    world.client.post(f"/bookings/{b['id']}/pay", headers=world.as_(who))
    return b


def attend_all(world, ids):
    world.clock.advance(days=10, hours=1)
    for i in ids:
        assert world.client.post(f"/bookings/{i}/attend", headers=world.as_(world.guide)).status_code == 200


def review(world, who, booking, ttype, tid, rating, text="a wonderful visit"):
    return world.client.post("/reviews", headers=world.as_(who), json={
        "booking_id": booking, "target_type": ttype, "target_id": tid, "rating": rating, "text": text})


def test_only_attended_visitors_review_each_target_once(world):
    v, w = world.visitors[:2]
    b = attended(world, v)
    assert review(world, v, b["id"], "SITE", world.site1, 5).status_code == 409  # has not attended yet
    attend_all(world, [b["id"]])
    assert review(world, w, b["id"], "SITE", world.site1, 5).status_code == 403  # someone else's booking
    assert review(world, v, b["id"], "SITE", "site-other", 5).status_code == 422
    ok = review(world, v, b["id"], "SITE", world.site1, 5)
    assert ok.status_code == 201
    assert review(world, v, b["id"], "SITE", world.site1, 4).status_code == 409
    for t, i in (("TOUR", world.tour), ("GUIDE", world.guide), ("SITE", world.site2)):
        assert review(world, v, b["id"], t, i, 3).status_code == 201
    targets = world.client.get(f"/bookings/{b['id']}/reviewable", headers=world.as_(v)).json()
    assert len(targets) == 4 and all(t["review_id"] for t in targets)


def test_sentiment_is_deduced_from_the_text_not_the_rating(world):
    v = world.visitors[0]
    b = attended(world, v)
    attend_all(world, [b["id"]])
    # a 1-star rating with warm words is still a positive review: the reviewer never declares sentiment
    rid = review(world, v, b["id"], "SITE", world.site1, 1, "wonderful and beautiful").json()
    assert rid["sentiment"] == "POSITIVE"
    assert world.client.post("/reviews", headers=world.as_(v), json={"booking_id": b["id"], "target_type": "TOUR", "target_id": world.tour,
                                                                    "rating": 5, "text": "wonderful", "sentiment": "NEGATIVE"}).status_code == 422
    A = world.as_(world.analytic)
    totals = lambda: world.client.get(f"/analytics/listings/SITE/{world.site1}/totals", headers=A).json()  # noqa: E731
    assert (totals()["REVIEW_POSITIVE"], totals()["REVIEW_NEGATIVE"]) == (1, 0)
    edited = world.client.patch(f"/reviews/{rid['id']}", headers=world.as_(v), json={"text": "too crowded and late"}).json()
    assert edited["sentiment"] == "NEGATIVE" and edited["rating"] == 1
    assert (totals()["REVIEW_POSITIVE"], totals()["REVIEW_NEGATIVE"]) == (0, 1)
    assert world.client.delete(f"/reviews/{rid['id']}", headers=world.as_(world.visitors[1])).status_code == 403
    assert world.client.delete(f"/reviews/{rid['id']}", headers=world.as_(world.desk)).status_code == 204
    assert (totals()["REVIEW_POSITIVE"], totals()["REVIEW_NEGATIVE"]) == (0, 0)


def test_site_page_combines_sources_and_is_cached(world):
    v = world.visitors[0]
    b = attended(world, v, 2)
    attend_all(world, [b["id"]])
    review(world, v, b["id"], "SITE", world.site1, 5, "wonderful church")
    first = world.client.get(f"/sites/{world.site1}/page").json()
    assert first["served_from"]["cache"] == "miss"
    assert first["rating"] == {"count": 1, "average": 5.0}
    assert [n["id"] for n in first["site"]["nearby_sites"]] == [world.site2]  # hand-picked, embedded
    assert first["stats"]["totals"]["ATTENDANCE"] == 2
    assert [r["text"] for r in first["top_reviews"]] == ["wonderful church"]
    assert world.client.get(f"/sites/{world.site1}/page").json()["served_from"]["cache"] == "hit"
    review(world, v, b["id"], "TOUR", world.tour, 4)  # a catalogue/review write drops the cached page
    assert world.client.get(f"/sites/{world.site1}/page").json()["served_from"]["cache"] == "miss"


def test_views_are_counted(world):
    for _ in range(3):
        world.client.get(f"/sites/{world.site1}/page")
    world.client.get(f"/tours/{world.tour}")
    A = world.as_(world.analytic)
    assert world.client.get(f"/analytics/listings/SITE/{world.site1}/totals", headers=A).json()["VIEW"] == 3
    assert world.client.get(f"/analytics/listings/TOUR/{world.tour}/totals", headers=A).json()["VIEW"] == 1


def test_nearby_is_embedded_by_hand_and_kept_in_sync(world):
    H = world.as_(world.desk)
    s1 = world.client.get(f"/sites/{world.site1}").json()
    assert [n["id"] for n in s1["nearby_sites"]] == [world.site2]
    assert [n["id"] for n in s1["nearby_guesthouses"]] == [world.house]
    assert s1["nearby_sites"][0]["location"] == {"lat": 31.6657, "lng": 35.2411}  # for maps and directions
    assert s1["city"]["name"]["en"] == "Bethlehem"
    s2 = world.client.get(f"/sites/{world.site2}").json()
    assert [n["id"] for n in s2["nearby_sites"]] == [world.site1]  # chosen when site2 was created
    # nothing is calculated: a site far away or never listed is not nearby
    far = world.client.post("/sites", headers=H, json=world.site_body("Far", 32.4, 35.3)).json()
    assert far["nearby_sites"] == [] and far["nearby_guesthouses"] == []
    # renaming / moving a site rewrites its copies inside other sites, guesthouses and tours
    world.client.put(f"/sites/{world.site2}", headers=H, json={**world.site_body("Herodion Fortress", 31.67, 35.24, [world.site1]), "name": {"en": "Herodion Fortress", "ar": "الهيروديون"}})
    assert world.client.get(f"/sites/{world.site1}").json()["nearby_sites"][0]["name"]["ar"] == "الهيروديون"
    assert world.client.get(f"/guesthouses/{world.house}").json()["nearby_sites"][1]["name"]["en"] == "Herodion Fortress"
    assert world.client.get(f"/tours/{world.tour}").json()["sites"][1]["name"]["en"] == "Herodion Fortress"
    # city rename reaches every embedded city
    world.client.put(f"/cities/{world.city}", headers=H, json={"name": {"en": "Bethlehem City", "ar": "بيت لحم"}, "location": {"lat": 31.7, "lng": 35.2}})
    assert world.client.get(f"/sites/{world.site1}").json()["city"]["name"]["ar"] == "بيت لحم"
    assert world.client.get(f"/guesthouses/{world.house}").json()["city"]["name"]["en"] == "Bethlehem City"
    # unknown ids are refused; deleting a site removes it from every nearby list (a site used by a tour must go through cancellation first)
    assert world.client.post("/sites", headers=H, json=world.site_body("Bad", 1, 1, ["site-nope"])).status_code == 422
    gone = far["id"]
    current = world.client.get(f"/guesthouses/{world.house}").json()
    body = {k: current[k] for k in ("name", "description", "location", "photos", "services", "contacts", "room_types")}
    assert world.client.put(f"/guesthouses/{world.house}", headers=H, json={**body, "city_id": world.city, "nearby_site_ids": [world.site1, gone]}).status_code == 200
    assert world.client.delete(f"/sites/{gone}", headers=H).status_code == 204
    assert [n["id"] for n in world.client.get(f"/guesthouses/{world.house}").json()["nearby_sites"]] == [world.site1]


def test_unknown_fields_are_rejected(world):
    body = world.site_body("Categorised", 1, 1)
    assert world.client.post("/sites", headers=world.as_(world.desk), json={**body, "category": "RELIGIOUS"}).status_code == 422


def test_roles(world):
    body = {"role": "GUIDE", "name": {"en": "X"}, "email": "x@t.example"}
    assert world.client.post("/accounts", json=body).status_code == 403
    assert world.client.post("/accounts", json=body, headers=world.as_(world.desk)).status_code == 403
    assert world.client.post("/accounts", json=body, headers=world.as_(world.admin)).status_code == 201
    assert world.client.post("/accounts", json={**body, "role": "VISITOR", "email": "v@t.example"}).status_code == 201
    assert world.client.post("/cities", json={"name": {"en": "c"}, "location": {"lat": 1, "lng": 1}}, headers=world.as_(world.visitors[0])).status_code == 403
    assert world.client.post("/cities", json={"name": {"en": "c"}, "location": {"lat": 1, "lng": 1}}, headers=world.as_(world.admin)).status_code == 201  # ADMIN holds DESK power
    assert world.client.get("/analytics/ratings?target_type=SITE", headers=world.as_(world.admin)).status_code == 200  # and ANALYTIC power


def test_sessions_live_in_the_cache(world):
    s = world.client.post("/sessions", json={"account_id": world.visitors[0]}).json()
    assert world.client.get("/analytics/sessions/active", headers=world.as_(world.analytic)).json()["items"][0]["account_id"] == world.visitors[0]
    world.client.delete(f"/sessions/{s['session_id']}")
    assert world.client.get("/analytics/sessions/active", headers=world.as_(world.analytic)).json()["items"] == []


def test_search_is_one_kind_at_a_time(world):
    hits = world.client.get("/search/sites", params={"q": "church"}).json()["items"]
    assert [h["id"] for h in hits] == [world.site1] and hits[0]["name"]["en"] == "Church"
    assert world.client.get("/search/tours", params={"q": "church"}).json()["items"] == []  # tours do not mention churches
    assert [h["id"] for h in world.client.get("/search/tours", params={"q": "bethlehem tour"}).json()["items"]] == [world.tour]
    assert world.client.get("/search", params={"q": "church"}).status_code == 404  # no mixed-kind endpoint


def test_guides_are_listed_searchable_and_show_their_tours(world):
    g = world.client.get("/guides").json()
    assert {x["id"] for x in g["items"]} == {world.guide, world.guide2}
    world.client.patch(f"/accounts/{world.guide}", headers=world.as_(world.guide), json={"bio": {"en": "Specialist in Roman fortresses"}, "languages": ["en", "de"]})
    assert [h["id"] for h in world.client.get("/search/guides", params={"q": "Roman fortresses"}).json()["items"]] == [world.guide]
    mine = world.client.get(f"/guides/{world.guide}/tours").json()["items"]
    assert [t["id"] for t in mine] == [world.tour] and mine[0]["status"] == "SCHEDULED"
    assert world.client.get(f"/guides/{world.guide2}/tours").json()["items"] == []
    world.clock.advance(days=10, hours=1)  # the tour is running
    assert world.client.get(f"/guides/{world.guide}/tours", params={"status": "RUNNING"}).json()["items"][0]["status"] == "RUNNING"
    world.clock.advance(hours=6)
    done = world.client.get(f"/guides/{world.guide}/tours", params={"status": "COMPLETED"}).json()["items"]
    assert [t["id"] for t in done] == [world.tour]


def test_tour_statuses_follow_the_clock(world):
    status = lambda: world.client.get(f"/tours/{world.tour}").json()["status"]  # noqa: E731
    assert status() == "SCHEDULED"
    world.clock.advance(days=10, hours=1)
    assert status() == "RUNNING"
    assert world.book(world.visitors[0], world.tour).status_code == 409  # no longer bookable
    world.clock.advance(hours=5)
    assert status() == "COMPLETED"
    assert world.client.post(f"/tours/{world.tour}/cancel", headers=world.as_(world.desk)).status_code == 409
    assert world.c.tours.advance_statuses() == 1  # the sweeper stores it
    assert world.c.tours.repo.get(world.tour).status == "COMPLETED"
    assert world.client.get("/tours").json()["items"] == []  # default list shows bookable tours only
    assert [t["id"] for t in world.client.get("/tours", params={"status": "COMPLETED"}).json()["items"]] == [world.tour]


def test_every_list_is_paginated(world):
    H = world.as_(world.desk)
    for i in range(4):
        world.client.post("/cities", headers=H, json={"name": {"en": f"City {i}"}, "location": {"lat": 1, "lng": 1}})
    first = world.client.get("/cities", params={"limit": 2}).json()
    assert len(first["items"]) == 2 and first["next_offset"] == 2 and first["limit"] == 2
    second = world.client.get("/cities", params={"limit": 2, "offset": first["next_offset"]}).json()
    last = world.client.get("/cities", params={"limit": 2, "offset": 4}).json()
    seen = [c["id"] for p in (first, second, last) for c in p["items"]]
    assert len(seen) == len(set(seen)) == 5 and last["next_offset"] is None
    for url in ("/accounts", "/guides", "/sites", "/guesthouses", "/tours", "/bookings", "/analytics/sessions/active"):
        r = world.client.get(url, params={"limit": 1}, headers=world.as_(world.admin))
        assert r.status_code == 200 and {"items", "limit", "offset", "next_offset"} <= set(r.json()), url
    assert world.client.get("/cities", params={"limit": 1000}).status_code == 422


def test_recommendations_come_from_the_vector_database(world):
    # two visitors share the interest; one attended the tour, so the other is recommended its sites
    a, b = world.visitors[:2]
    for who in (a, b):
        world.client.patch(f"/accounts/{who}", headers=world.as_(who), json={"interests": ["roman", "fortress"]})
    bk = attended(world, a)
    attend_all(world, [bk["id"]])
    rec = world.client.get("/recommendations", headers=world.as_(b)).json()
    assert world.site2 in [s["id"] for s in rec["matching_sites"]]
    assert {s["id"] for s in rec["similar_visitors_also_visited"]} == {world.site1, world.site2}
    mine = world.client.get("/recommendations", headers=world.as_(a)).json()
    assert world.site1 not in [s["id"] for s in mine["matching_sites"]]  # never recommend what they already visited


def test_outages_of_cache_search_and_analytics_degrade_instead_of_failing(world):
    class Down:
        """Stands in for a database that is unreachable."""
        def close(self):
            pass

        def __getattr__(self, name):
            def boom(*a, **k):
                raise ConnectionError("down")
            return boom

    v = world.visitors[0]
    world.c.ctx.cache, world.c.ctx.search, world.c.ctx.analytics = Down(), Down(), Down()
    page = world.client.get(f"/sites/{world.site1}/page")
    assert page.status_code == 200
    served = page.json()["served_from"]
    assert served["stats"] == "unavailable" and served["similar_sites"] == "unavailable" and page.json()["site"]["id"] == world.site1
    assert world.client.get("/sites").status_code == 200
    b = world.book(v, world.tour, 2)  # booking still works; analytics is a derived copy
    assert b.status_code == 201
    assert world.client.post("/cities", json={"name": {"en": "X"}, "location": {"lat": 1, "lng": 1}}, headers=world.as_(world.desk)).status_code == 201
    assert world.client.get("/health").json()["status"] == "degraded"
