"""Request bodies as flat form fields, so /docs shows one box per field, with the format rules checked on the way in.

Bilingual texts are two fields (`name_ar`, `name_en`; one is enough) and lists are repeated fields.
`to_in()` turns a form into what the services take."""

from .accounts import (
    AccountForm,
    GuideForm,
    GuideFormData,
    ProfileFields,
    ProfileForm,
    ProfileFormData,
    StaffForm,
    StaffFormData,
    VisitorForm,
    VisitorFormData,
)
from .bookings import BookingQuery
from .places import (
    ContactForm,
    ContactFormData,
    GuestHouseForm,
    GuestHouseFormData,
    RoomForm,
    RoomFormData,
    SiteForm,
    SiteFormData,
)
from .reviews import ReviewForm, ReviewFormData, ReviewPatchForm, ReviewPatchFormData
from .tours import TourForm, TourFormData

__all__ = [
    "AccountForm",
    "BookingQuery",
    "ContactForm",
    "ContactFormData",
    "GuestHouseForm",
    "GuestHouseFormData",
    "GuideForm",
    "GuideFormData",
    "ProfileFields",
    "ProfileForm",
    "ProfileFormData",
    "ReviewForm",
    "ReviewFormData",
    "ReviewPatchForm",
    "ReviewPatchFormData",
    "RoomForm",
    "RoomFormData",
    "SiteForm",
    "SiteFormData",
    "StaffForm",
    "StaffFormData",
    "TourForm",
    "TourFormData",
    "VisitorForm",
    "VisitorFormData",
]
