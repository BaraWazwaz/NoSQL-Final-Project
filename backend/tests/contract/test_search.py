from __future__ import annotations

from app.controllers.search import SearchDocument
from app.models.enums import SearchKind


def docs(uid):
    return [
        SearchDocument(id=f"s1-{uid}", kind=SearchKind.SITE, text={"en": "Ancient Roman terraces and irrigation channels", "ar": "مدرجات رومانية قديمة وقنوات ري"}),
        SearchDocument(id=f"s2-{uid}", kind=SearchKind.SITE, text={"en": "Byzantine church with colourful floor mosaics", "ar": "كنيسة بيزنطية بفسيفساء ملونة"}),
        SearchDocument(id=f"r1-{uid}", kind=SearchKind.REVIEW, text={"en": "Loved the mosaics, a beautiful church"}, metadata={"target_id": f"s2-{uid}"}),
    ]


def test_search_finds_and_filters_by_kind(search, uid):
    search.index(docs(uid))
    hits = search.search("church mosaics", limit=10)
    ids = [h.id for h in hits]
    assert f"s2-{uid}" in ids and f"r1-{uid}" in ids
    assert all(h.kind == SearchKind.SITE for h in search.search("church mosaics", [SearchKind.SITE], 10))
    assert search.search("church mosaics", limit=1)[0].score >= hits[-1].score


def test_search_works_in_arabic(search, uid):
    search.index(docs(uid))
    assert f"s2-{uid}" in [h.id for h in search.search("كنيسة فسيفساء")]


def test_similar_excludes_itself_and_delete_works(search, uid):
    search.index(docs(uid))
    similar = [h.id for h in search.similar(SearchKind.SITE, f"s2-{uid}", limit=5)]
    assert f"s2-{uid}" not in similar
    search.delete(SearchKind.REVIEW, f"r1-{uid}")
    assert f"r1-{uid}" not in [h.id for h in search.search("church mosaics")]
    search.delete(SearchKind.SITE, f"s1-{uid}")
    search.delete(SearchKind.SITE, f"s2-{uid}")


def test_reindex_replaces(search, uid):
    search.index([SearchDocument(id=f"x-{uid}", kind=SearchKind.SITE, text={"en": "volcano"})])
    search.index([SearchDocument(id=f"x-{uid}", kind=SearchKind.SITE, text={"en": "glacier"})])
    assert f"x-{uid}" not in [h.id for h in search.search("volcano")]
    assert f"x-{uid}" in [h.id for h in search.search("glacier")]
    search.delete(SearchKind.SITE, f"x-{uid}")
