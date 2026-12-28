from enum import StrEnum


class Role(StrEnum):
    VISITOR = "VISITOR"
    GUIDE = "GUIDE"
    DESK = "DESK"
    ANALYST = "ANALYST"
    ADMIN = "ADMIN"  # holds every DESK and ANALYST power


class ListingType(StrEnum):
    """Things that can be viewed, booked and measured."""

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
    """The guide moves a tour: SCHEDULED -> RUNNING (start) -> COMPLETED (conclude); CANCELLED (abort) from the first two."""

    SCHEDULED = "SCHEDULED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class BookingStatus(StrEnum):
    """Team name -> code name:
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
    """Deduced from the text of a review by a pretrained model; never chosen by the reviewer."""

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
    """Semantic search exists for sites and guesthouses only."""

    SITE = "SITE"
    GUESTHOUSE = "GUESTHOUSE"


class ContactMethod(StrEnum):
    PHONE = "PHONE"
    WHATSAPP = "WHATSAPP"
    EMAIL = "EMAIL"
    FACEBOOK = "FACEBOOK"
    INSTAGRAM = "INSTAGRAM"
    WEBSITE = "WEBSITE"
