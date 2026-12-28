"""The Firestore repositories as the fields of `Repositories`."""

from __future__ import annotations

from typing import Any
from google.cloud import firestore

from .accounts import FirestoreAccountRepository
from .bookings import FirestoreBookingRepository
from .photos import FirestorePhotoRepository
from .places import FirestoreGuestHouseRepository, FirestoreSiteRepository
from .reviews import FirestoreReviewRepository
from .tours import FirestoreTourRepository


def firestore_repositories(project: str) -> dict[str, Any]:
    """The fields of `Repositories` that live in Firestore. The client finds GOOGLE_APPLICATION_CREDENTIALS or FIRESTORE_EMULATOR_HOST by itself."""
    client = firestore.Client(project=project)
    return {
        repository.name: repository(client)
        for repository in (
            FirestoreAccountRepository,
            FirestoreSiteRepository,
            FirestoreGuestHouseRepository,
            FirestoreTourRepository,
            FirestoreBookingRepository,
            FirestoreReviewRepository,
            FirestorePhotoRepository,
        )
    }
