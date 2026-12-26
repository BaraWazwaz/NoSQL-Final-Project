"""One fixture per collection, run once for every implementation in implementations.py."""
import pytest

from . import implementations as I


def fixture_for(name, implementations):
    @pytest.fixture(name=name, params=implementations)
    def repository(request):
        return request.param()
    return repository


accounts = fixture_for("accounts", I.ACCOUNTS)
sites = fixture_for("sites", I.SITES)
guesthouses = fixture_for("guesthouses", I.GUESTHOUSES)
tours = fixture_for("tours", I.TOURS)
bookings = fixture_for("bookings", I.BOOKINGS)
reviews = fixture_for("reviews", I.REVIEWS)
analytics = fixture_for("analytics", I.ANALYTICS)
search = fixture_for("search", I.SEARCH)
cache = fixture_for("cache", I.CACHE)
