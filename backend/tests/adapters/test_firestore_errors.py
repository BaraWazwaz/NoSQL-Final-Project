"""What the Firestore adapter does with the errors Firestore raises."""

import pytest
from google.api_core import exceptions as google_errors

from app.errors import RepositoryUnavailable
from app.repositories.firestore.documents import firestore_errors


def test_a_missing_index_becomes_a_503_that_says_how_to_create_it():
    error = google_errors.FailedPrecondition(
        "The query requires an index. You can create it here: https://console.firebase.google.com/v1/r/project/p/firestore/indexes?create_composite=abc"
    )

    with pytest.raises(RepositoryUnavailable) as raised:
        with firestore_errors():
            raise error

    assert "needs an index" in str(raised.value)
    assert "create_composite=abc" in str(raised.value)


def test_other_failed_preconditions_stay_as_they_are():
    with pytest.raises(google_errors.FailedPrecondition):
        with firestore_errors():
            raise google_errors.FailedPrecondition("something else")
