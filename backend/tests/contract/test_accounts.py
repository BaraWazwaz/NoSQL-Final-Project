"""AccountRepository: one collection holding every role."""

from app.models.entities import Admin, Guide, SiteRef, Visitor, account_adapter

from .samples import text


def site_ref(id):
    return SiteRef(id=id, name=text("Site"))


def save_sample_accounts(accounts):
    accounts.insert_or_replace(
        Guide(id="g1", name=text("Omar"), email="g1@test.example", expertise=[site_ref("s1"), site_ref("s2")])
    )
    accounts.insert_or_replace(Guide(id="g2", name=text("Layla"), email="g2@test.example", expertise=[site_ref("s2")]))
    accounts.insert_or_replace(Visitor(id="v1", name=text("Sara"), email="v1@test.example", interests=["food"]))
    accounts.insert_or_replace(Admin(id="a1", name=text("Nour"), email="a1@test.example"))


def test_an_account_is_stored_as_the_class_of_its_role_and_found_by_its_exact_email(accounts):
    save_sample_accounts(accounts)

    assert isinstance(accounts.get("g1"), Guide)
    assert isinstance(accounts.get("v1"), Visitor)
    assert isinstance(accounts.get("a1"), Admin)
    assert not hasattr(accounts.get("a1"), "expertise")  # each role has only its own fields
    assert accounts.get("nobody") is None

    stored = accounts.get("g1").model_dump(mode="json")  # what a document database holds

    assert isinstance(account_adapter.validate_python(stored), Guide)  # the right class comes back from the document

    assert accounts.get_by_email("v1@test.example").id == "v1"
    assert accounts.get_by_email("V1@test.example") is None  # the service lowercases, the repository does not
    assert accounts.get_by_email("none@test.example") is None


def test_accounts_are_listed_by_role_and_guides_by_site_and_name(accounts):
    save_sample_accounts(accounts)

    assert [a.id for a in accounts.list_page("GUIDE", 10, 0)] == ["g1", "g2"]
    assert [a.id for a in accounts.list_page("VISITOR", 10, 0)] == ["v1"]
    assert [a.id for a in accounts.list_page("GUIDE", 1, 1)] == ["g2"]  # limit and offset
    assert [a.id for a in accounts.list_guides("s2", None, 10, 0)] == ["g1", "g2"]
    assert [a.id for a in accounts.list_guides("s1", None, 10, 0)] == ["g1"]
    assert [a.id for a in accounts.list_guides(None, "layl", 10, 0)] == ["g2"]  # "contains", ignoring case


def test_a_reference_is_added_once_and_an_account_can_be_deleted(accounts):
    save_sample_accounts(accounts)

    accounts.add_reference("g1", "tours/t1")
    accounts.add_reference("g1", "tours/t1")

    assert accounts.get("g1").referenced_at == ["tours/t1"]
    accounts.delete("g1")
    assert accounts.get("g1") is None
