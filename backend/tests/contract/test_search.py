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
    sites = search.search("church mosaics", SearchKind.SITE, 10)
    reviews = search.search("church mosaics", SearchKind.REVIEW, 10)
    assert f"s2-{uid}" in [h.id for h in sites] and f"r1-{uid}" in [h.id for h in reviews]
    assert all(h.kind == SearchKind.SITE for h in sites) and all(h.kind == SearchKind.REVIEW for h in reviews)  # one kind per query
    assert f"r1-{uid}" not in [h.id for h in sites]
    assert search.search("church mosaics", SearchKind.SITE, 1)[0].score >= sites[-1].score


def test_search_works_in_arabic(search, uid):
    search.index(docs(uid))
    assert f"s2-{uid}" in [h.id for h in search.search("كنيسة فسيفساء", SearchKind.SITE)]


def test_similar_excludes_itself_and_delete_works(search, uid):
    search.index(docs(uid))
    similar = [h.id for h in search.similar(SearchKind.SITE, f"s2-{uid}", limit=5)]
    assert f"s2-{uid}" not in similar
    search.delete(SearchKind.REVIEW, f"r1-{uid}")
    assert f"r1-{uid}" not in [h.id for h in search.search("church mosaics", SearchKind.REVIEW)]
    search.delete(SearchKind.SITE, f"s1-{uid}")
    search.delete(SearchKind.SITE, f"s2-{uid}")


def test_reindex_replaces(search, uid):
    search.index([SearchDocument(id=f"x-{uid}", kind=SearchKind.SITE, text={"en": "volcano"})])
    search.index([SearchDocument(id=f"x-{uid}", kind=SearchKind.SITE, text={"en": "glacier"})])
    assert f"x-{uid}" not in [h.id for h in search.search("volcano", SearchKind.SITE)]
    assert f"x-{uid}" in [h.id for h in search.search("glacier", SearchKind.SITE)]
    search.delete(SearchKind.SITE, f"x-{uid}")


def test_similar_stays_inside_the_kind(search, uid):
    search.index(docs(uid) + [SearchDocument(id=f"v-{uid}", kind=SearchKind.VISITOR, text={"en": "church mosaics"}, metadata={"visited": "a,b"})])
    assert {h.kind for h in search.similar(SearchKind.SITE, f"s2-{uid}", limit=10)} <= {SearchKind.SITE}
    assert search.similar(SearchKind.VISITOR, f"v-{uid}") == [] or all(h.kind == SearchKind.VISITOR for h in search.similar(SearchKind.VISITOR, f"v-{uid}"))
    search.delete(SearchKind.VISITOR, f"v-{uid}")


def test_sentiment_from_content(search):
    from app.models.enums import Sentiment
    assert search.sentiment("A wonderful experience, I loved every minute and would recommend it") == Sentiment.POSITIVE
    assert search.sentiment("Too crowded, we started late and the guide was rude") == Sentiment.NEGATIVE
    assert search.sentiment("تجربة رائعة وأنصح بها بشدة") == Sentiment.POSITIVE
    assert search.sentiment("كان المكان مزدحماً وتأخر البدء") == Sentiment.NEGATIVE
    assert search.sentiment("We visited on Tuesday.") == Sentiment.NEUTRAL
