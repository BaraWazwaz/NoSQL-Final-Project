"""The filters behind the desk's and the analyst's lists, on the sample data."""

from app.repositories.mock.photos import MockPhotoRepository
from app.seed.loader import seed


def test_bookings_filter_by_start_dates_and_reviews_by_kind_feeling_and_dates(world, tmp_path):
    w = world
    w.c.context.repositories.photos = MockPhotoRepository(tmp_path)
    seed(w.c)
    desk, admin = w.h(w.desk), w.h(w.admin)

    everything = w.client.get("/bookings", headers=desk).json()
    middle = everything[len(everything) // 2]["window_start"]
    later = w.client.get("/bookings", params={"from_date": middle}, headers=desk).json()
    earlier = w.client.get("/bookings", params={"to_date": middle, "status": "ATTENDED"}, headers=desk).json()
    assert 0 < len(later) < len(everything)
    assert all(b["window_start"] >= middle for b in later)
    assert earlier and all(b["window_start"] <= middle and b["status"] == "ATTENDED" for b in earlier)

    reviews = w.client.get("/reviews", headers=admin).json()
    guides = w.client.get("/reviews", params={"target_type": "GUIDE"}, headers=admin).json()
    negative = w.client.get("/reviews", params={"sentiment": "NEGATIVE"}, headers=admin).json()
    recent = w.client.get(
        "/reviews", params={"from_date": reviews[len(reviews) // 2]["created_at"]}, headers=admin
    ).json()
    assert guides and all(r["target_type"] == "GUIDE" for r in guides)
    assert negative and all(r["sentiment"] == "NEGATIVE" for r in negative)
    assert 0 < len(recent) < len(reviews)
    assert (
        w.client.get("/reviews", params={"target_type": "GUIDE", "sentiment": "NEGATIVE"}, headers=admin).status_code
        == 422
    )
