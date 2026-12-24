from enum import StrEnum


class Role(StrEnum):
    VISITOR = "VISITOR"
    GUIDE = "GUIDE"
    DESK = "DESK"
    ANALYTIC = "ANALYTIC"
    ADMIN = "ADMIN"  # holds every DESK and ANALYTIC power


class SiteCategory(StrEnum):
    ARCHAEOLOGICAL = "ARCHAEOLOGICAL"
    RELIGIOUS = "RELIGIOUS"
    HISTORIC_TOWN = "HISTORIC_TOWN"
    MUSEUM = "MUSEUM"
    NATURAL = "NATURAL"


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
    SCHEDULED = "SCHEDULED"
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
    POSITIVE = "POSITIVE"   # 4-5 stars
    NEUTRAL = "NEUTRAL"     # 3 stars
    NEGATIVE = "NEGATIVE"   # 1-2 stars


class MetricKind(StrEnum):
    VIEW = "VIEW"
    BOOKING = "BOOKING"
    ATTENDANCE = "ATTENDANCE"
    REVIEW_POSITIVE = "REVIEW_POSITIVE"
    REVIEW_NEGATIVE = "REVIEW_NEGATIVE"


class SearchKind(StrEnum):
    SITE = "SITE"
    TOUR = "TOUR"
    GUESTHOUSE = "GUESTHOUSE"
    REVIEW = "REVIEW"
