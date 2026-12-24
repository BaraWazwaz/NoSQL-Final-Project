from __future__ import annotations


def attended(world, who, units=1, key=None):
    b = world.book(who, world.tour, units, key=key).json()
    world.client.post(f"/bookings/{b['id']}/pay", headers=world.as_(who))
    return b


def attend_all(world, ids):
    world.clock.advance(days=10, hours=1)
    for i in ids:
        assert world.client.post(f"/bookings/{i}/attend", headers=world.as_(world.guide)).status_code == 200


def review(world, who, booking, ttype, tid, rating, text="nice"):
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


def test_review_counts_follow_edits_and_deletes(world):
    v = world.visitors[0]
    b = attended(world, v)
    attend_all(world, [b["id"]])
    rid = review(world, v, b["id"], "SITE", world.site1, 5).json()["id"]
    A = world.as_(world.analytic)
    totals = lambda: world.client.get(f"/analytics/listings/SITE/{world.site1}/totals", headers=A).json()  # noqa: E731
    assert (totals()["REVIEW_POSITIVE"], totals()["REVIEW_NEGATIVE"]) == (1, 0)
    world.client.patch(f"/reviews/{rid}", headers=world.as_(v), json={"rating": 1})
    assert (totals()["REVIEW_POSITIVE"], totals()["REVIEW_NEGATIVE"]) == (0, 1)
    assert world.client.delete(f"/reviews/{rid}", headers=world.as_(world.visitors[1])).status_code == 403
    assert world.client.delete(f"/reviews/{rid}", headers=world.as_(world.desk)).status_code == 204
    assert (totals()["REVIEW_POSITIVE"], totals()["REVIEW_NEGATIVE"]) == (0, 0)


def test_site_page_combines_sources_and_is_cached(world):
    v = world.visitors[0]
    b = attended(world, v, 2)
    attend_all(world, [b["id"]])
    review(world, v, b["id"], "SITE", world.site1, 5, "wonderful church")
    first = world.client.get(f"/sites/{world.site1}/page").json()
    assert first["served_from"]["cache"] == "miss"
    assert first["rating"] == {"count": 1, "average": 5.0}
    assert first["site"]["nearby_sites"][0]["id"] == world.site2  # embedded array, distance sorted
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


def test_nearby_and_city_are_embedded_and_kept_in_sync(world):
    H = world.as_(world.desk)
    s1 = world.client.get(f"/sites/{world.site1}").json()
    assert [n["id"] for n in s1["nearby_sites"]] == [world.site2]
    assert [n["id"] for n in s1["nearby_guesthouses"]] == [world.house]
    assert s1["city"]["name"]["en"] == "Bethlehem"
    world.client.put(f"/cities/{world.city}", headers=H, json={"name": {"en": "Bethlehem City", "ar": "بيت لحم"}, "location": {"lat": 31.7, "lng": 35.2}})
    assert world.client.get(f"/sites/{world.site1}").json()["city"]["name"]["ar"] == "بيت لحم"
    assert world.client.get(f"/guesthouses/{world.house}").json()["city"]["name"]["en"] == "Bethlehem City"
    far = world.client.post("/sites", headers=H, json={"name": {"en": "Far"}, "description": {"en": "x"}, "category": "NATURAL",
                                                      "location": {"lat": 32.4, "lng": 35.3}, "city_id": world.city}).json()
    assert far["nearby_sites"] == []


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
    assert world.client.get("/analytics/sessions/active", headers=world.as_(world.analytic)).json()["count"] == 1
    world.client.delete(f"/sessions/{s['session_id']}")
    assert world.client.get("/analytics/sessions/active", headers=world.as_(world.analytic)).json()["count"] == 0


def test_bilingual_search_and_recommendations(world):
    r = world.client.get("/search", params={"q": "church"}).json()
    assert r and r[0]["id"] == world.site1 and r[0]["title"]["en"] == "Church"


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
