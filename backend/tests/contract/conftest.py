"""One fixture per collection, run once for every implementation in implementations.py."""

import pytest

from . import implementations


def fixture_for(name, implementations):
    @pytest.fixture(name=name, params=implementations)
    def repository(request):
        return request.param()

    return repository


accounts = fixture_for("accounts", implementations.ACCOUNTS)
sites = fixture_for("sites", implementations.SITES)
guesthouses = fixture_for("guesthouses", implementations.GUESTHOUSES)
tours = fixture_for("tours", implementations.TOURS)
bookings = fixture_for("bookings", implementations.BOOKINGS)
reviews = fixture_for("reviews", implementations.REVIEWS)
analytics = fixture_for("analytics", implementations.ANALYTICS)
search = fixture_for("search", implementations.SEARCH)
photos = fixture_for("photos", implementations.PHOTOS)
cache = fixture_for("cache", implementations.CACHE)
