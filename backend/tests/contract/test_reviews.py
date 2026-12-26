"""ReviewRepository: listing, sorting by sentiment, and the ratings per target."""

from app.models.enums import ReviewTarget, Sentiment

from .samples import review


def ids(reviews, target_id=None):
    return [r.id for r in reviews.list_reviews(target_id)]


def save_three_reviews(reviews):
    reviews.insert_or_replace(review("r1", "s1", 5, Sentiment.POSITIVE, minutes=1))
    reviews.insert_or_replace(review("r2", "s1", 1, Sentiment.NEGATIVE, minutes=2))
    reviews.insert_or_replace(review("r3", "s2", 4, Sentiment.POSITIVE, minutes=3))


def test_ratings_count_average_and_rank_targets_and_forget_deleted_reviews(reviews):
    save_three_reviews(reviews)

    assert reviews.rating_summary(ReviewTarget.SITE, "s1") == (2, 3.0)
    assert reviews.rating_summary(ReviewTarget.SITE, "zz") == (0, None)

    ranking = reviews.rating_ranking(ReviewTarget.SITE)

    assert [(row.target_id, row.average) for row in ranking] == [("s2", 4.0), ("s1", 3.0)]

    reviews.delete("r2")

    assert reviews.get("r2") is None
    assert reviews.rating_summary(ReviewTarget.SITE, "s1") == (1, 5.0)


def test_reviews_are_listed_newest_first_and_filtered_by_target(reviews):
    save_three_reviews(reviews)

    assert ids(reviews) == ["r3", "r2", "r1"]
    assert ids(reviews, "s1") == ["r2", "r1"]
    assert ids(reviews, "nobody") == []
