"""ReviewRepository: listing, sorting by sentiment, and the ratings per target."""

from app.models.enums import ReviewTarget, Sentiment

from .samples import review

NO_FILTER = {"target_type": None, "target_id": None, "sentiment": None, "sort": "newest", "limit": 10, "offset": 0}


def ids(reviews, **filters):
    return [r.id for r in reviews.list_page(**{**NO_FILTER, **filters})]


def save_three_reviews(reviews):
    reviews.insert_or_replace(review("r1", "s1", 5, Sentiment.POSITIVE, minutes=1))
    reviews.insert_or_replace(review("r2", "s1", 1, Sentiment.NEGATIVE, minutes=2))
    reviews.insert_or_replace(review("r3", "s2", 4, Sentiment.POSITIVE, minutes=3))


def test_ratings_count_average_and_rank_targets_and_forget_deleted_reviews(reviews):
    save_three_reviews(reviews)

    assert reviews.rating_summary(ReviewTarget.SITE, "s1") == (2, 3.0)
    assert reviews.rating_summary(ReviewTarget.SITE, "zz") == (0, None)

    ranking = reviews.rating_ranking(ReviewTarget.SITE, 10, 0)

    assert [(row.target_id, row.average) for row in ranking] == [("s2", 4.0), ("s1", 3.0)]

    reviews.delete("r2")

    assert reviews.get("r2") is None
    assert reviews.rating_summary(ReviewTarget.SITE, "s1") == (1, 5.0)


def test_reviews_are_sorted_by_time_or_sentiment(reviews):
    save_three_reviews(reviews)

    assert ids(reviews, sort="newest") == ["r3", "r2", "r1"]
    assert ids(reviews, sort="oldest") == ["r1", "r2", "r3"]
    assert ids(reviews, sort="positive") == [
        "r1",
        "r3",
        "r2",
    ]  # the more positive text first; the better rating breaks a tie
    assert ids(reviews, sort="negative") == ["r2", "r3", "r1"]


def test_reviews_are_filtered_by_target_and_sentiment_and_paged(reviews):
    save_three_reviews(reviews)

    assert ids(reviews, target_id="s1") == ["r2", "r1"]
    assert ids(reviews, target_type=ReviewTarget.GUIDE) == []
    assert ids(reviews, sentiment=Sentiment.NEGATIVE) == ["r2"]
    assert ids(reviews, limit=1, offset=1) == ["r2"]
