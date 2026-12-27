"""The Firestore adapter: accounts, sites, guesthouses, tours, bookings and reviews. (Photos are files: that is Firebase Storage, not Firestore.)

One collection per repository, one document per entity: `to_document(entity)` with two changes that make it searchable:
* datetimes at the top level are stored as Firestore timestamps, so they compare as moments in time and not as text;
* tours and guides also get `site_ids`, because Firestore cannot look for an id inside a list of embedded copies.
"""

from .accounts import FirestoreAccountRepository
from .bookings import FirestoreBookingRepository
from .bundle import firestore_repositories
from .photos import FirestorePhotoRepository
from .places import FirestoreGuestHouseRepository, FirestoreSiteRepository
from .reviews import FirestoreReviewRepository
from .tours import FirestoreTourRepository

__all__ = [
    "FirestoreAccountRepository",
    "FirestoreBookingRepository",
    "FirestoreGuestHouseRepository",
    "FirestorePhotoRepository",
    "FirestoreReviewRepository",
    "FirestoreSiteRepository",
    "FirestoreTourRepository",
    "firestore_repositories",
]
