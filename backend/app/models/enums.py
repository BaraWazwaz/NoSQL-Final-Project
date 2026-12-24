from enum import StrEnum


class Role(StrEnum):
    VISITOR = "VISITOR"
    GUIDE = "GUIDE"
    DESK = "DESK"
    ANALYTIC = "ANALYTIC"
    ADMIN = "ADMIN"  # holds every DESK and ANALYTIC power


class ListingType(StrEnum):
    """Things that can be booked, viewed and measured."""
    TOUR = "TOUR"
    SITE = "SITE"
    GUESTHOUSE = "GUESTHOUSE"


class BookableType(StrEnum):
    TOUR = "TOUR"
    GUESTHOUSE = "GUESTHOUSE"


class ReviewTarget(StrEnum):
    TOUR = "TOUR"
    SITE = "SITE"
    GUIDE = "GUIDE"
    GUESTHOUSE = "GUESTHOUSE"


class TourStatus(StrEnum):
    """SCHEDULED -> RUNNING (at starts_at) -> COMPLETED (at ends_at); CANCELLED from SCHEDULED.
    The API always reports the status for the current time; a background task also stores it."""
    SCHEDULED = "SCHEDULED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class BookingStatus(StrEnum):
    """Team name -> code name (see docs/DESIGN.md, "Naming changes"):
    Requested (client only)     -> not a stored state
    Confirmed (pending payment) -> PENDING_PAYMENT
    Completed (payment done)    -> PAID
    Cancelled (refunded)        -> CANCELLED
    Participated                -> ATTENDED
    (new) unpaid for 20 minutes -> EXPIRED
    """
    PENDING_PAYMENT = "PENDING_PAYMENT"
    PAID = "PAID"
    ATTENDED = "ATTENDED"
    CANCELLED = "CANCELLED"
    EXPIRED = "EXPIRED"


class Sentiment(StrEnum):
    """Deduced from the text of a review by the search controller's embeddings; never chosen by the reviewer."""
    POSITIVE = "POSITIVE"
    NEUTRAL = "NEUTRAL"
    NEGATIVE = "NEGATIVE"


class MetricKind(StrEnum):
    VIEW = "VIEW"
    BOOKING = "BOOKING"
    ATTENDANCE = "ATTENDANCE"
    REVIEW_POSITIVE = "REVIEW_POSITIVE"
    REVIEW_NEGATIVE = "REVIEW_NEGATIVE"


class SearchKind(StrEnum):
    """One vector collection per kind. Customers search one kind at a time; VISITOR is internal (recommendations)."""
    SITE = "SITE"
    TOUR = "TOUR"
    GUESTHOUSE = "GUESTHOUSE"
    GUIDE = "GUIDE"
    REVIEW = "REVIEW"
    VISITOR = "VISITOR"
