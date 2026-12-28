"""Who may do what with accounts: sign-up routes, formats, and the profile of each account type."""

from __future__ import annotations

from ..conftest import Api


def test_everything_needs_an_account(world: Api):
    w = world
    assert w.client.get("/sites").status_code == 401
    assert w.client.get("/sites", headers={"X-Account-Id": "nope"}).status_code == 401
    assert w.client.get("/sites", headers=w.h(w.visitors[0])).status_code == 200


def test_each_account_type_has_its_own_route(world: Api):
    w = world
    body = {"name_en": "New", "email": "new@test.example"}
    assert w.client.post("/accounts/visitors", data=body).status_code == 201  # open sign-up
    assert w.client.post("/accounts/visitors", data=body).status_code == 409  # same email
    guide = {"name_en": "G", "email": "g@test.example", "expertise_site_ids": [w.site]}
    assert w.client.post("/accounts/guides", data=guide).status_code == 401
    assert w.client.post("/accounts/guides", data=guide, headers=w.h(w.desk)).status_code == 403  # only the admin
    made = w.client.post("/accounts/guides", data=guide, headers=w.h(w.admin)).json()
    assert (made["role"], made["expertise"][0]["id"]) == ("GUIDE", w.site)  # the guide embeds a copy of the site
    for route, role in (("desk", "DESK"), ("analysts", "ANALYST"), ("admins", "ADMIN")):
        r = w.client.post(
            f"/accounts/{route}", data={"name_en": role, "email": f"{role.lower()}@test.example"}, headers=w.h(w.admin)
        )
        assert (r.status_code, r.json()["role"]) == (201, role)
        assert not {"bio", "pfp", "interests", "expertise"} & r.json().keys()  # staff accounts carry no profile
    visitor = w.client.post("/accounts/visitors", data={"name_en": "V", "email": "v@test.example"}).json()
    assert "expertise" not in visitor and visitor["role"] == "VISITOR"
    assert (
        w.client.post("/accounts/visitors", data={"email": "x@test.example"}).status_code == 422
    )  # a name in some language is needed


def test_input_formats_are_checked(world: Api):
    w = world
    bad_email = w.client.post("/accounts/visitors", data={"name_en": "X", "email": "not-an-email"})
    assert (bad_email.status_code, bad_email.json()["error"]["code"]) == (422, "INVALID")
    H = w.h(w.admin)
    site = {"name_en": "x", "description_en": "y", "city": "c", "lat": 31, "lng": 35}
    assert w.client.post("/sites", data={**site, "lat": 95}, headers=H).status_code == 422
    assert w.client.post("/sites", data={**site, "photo_urls": ["javascript:alert(1)"]}, headers=H).status_code == 422
    assert w.client.post("/sites", data={**site, "nearby_site_ids": ["bad id!"]}, headers=H).status_code == 422
    contact = {"line_name_en": "Reception", "contact_method": "PHONE", "contact_address": "call me maybe"}
    assert w.client.post(f"/guesthouses/{w.house}/contacts", data=contact, headers=H).status_code == 422
    assert (
        w.client.post(
            f"/guesthouses/{w.house}/contacts", data={**contact, "contact_address": "+970 2 274 0000"}, headers=H
        ).status_code
        == 201
    )
    assert w.client.post("/tours", data={**w.tour_body(), "capacity": 0}, headers=w.h(w.guide)).status_code == 422
    assert (
        w.book(w.visitors[0], w.make_tour(), key="short").status_code == 422
    )  # the Idempotency-Key must be 8+ characters


def test_profiles_by_account_type(world: Api):
    w = world
    r = w.client.patch(
        f"/accounts/{w.guide}",
        data={"expertise_site_ids": [w.site, w.site2], "bio_en": "Licensed guide"},
        headers=w.h(w.guide),
    )
    assert r.status_code == 200 and [s["id"] for s in r.json()["expertise"]] == [w.site, w.site2]
    ids = lambda q: [g["id"] for g in w.client.get(f"/guides{q}", headers=w.h(w.visitors[0])).json()]  # noqa: E731
    assert ids(f"?site_id={w.site2}") == [w.guide] and len(ids("")) == 2
    assert w.client.patch(f"/accounts/{w.guide}", data={"bio_en": "x"}, headers=w.h(w.guide2)).status_code == 403
    assert (
        w.client.patch(f"/accounts/{w.guide}", data={"expertise_site_ids": ["nope"]}, headers=w.h(w.guide)).status_code
        == 422
    )
    assert set(w.client.get("/guides", headers=w.h(w.visitors[0])).json()[0]) == {"id", "name", "pfp"}  # a Ref
    assert set(w.client.get("/accounts", headers=w.h(w.desk)).json()[0]) == {"id", "name", "role", "pfp"}
    assert w.client.get(f"/guides/{w.visitors[0]}", headers=w.h(w.guide)).status_code == 404
    # a visitor has no expertise and a desk account has no profile at all
    assert (
        w.client.patch(
            f"/accounts/{w.visitors[0]}", data={"expertise_site_ids": [w.site]}, headers=w.h(w.visitors[0])
        ).status_code
        == 422
    )
    assert w.client.patch(
        f"/accounts/{w.visitors[0]}", data={"interests": ["food"], "bio_en": "Hi"}, headers=w.h(w.visitors[0])
    ).json()["interests"] == ["food"]
    assert w.client.patch(f"/accounts/{w.desk}", data={"bio_en": "Hi"}, headers=w.h(w.desk)).status_code == 422
