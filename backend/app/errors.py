"""Domain errors. Each maps to one HTTP status and a stable machine-readable `code`."""

from __future__ import annotations

from typing import Any


class AppError(Exception):
    status = 400
    code = "ERROR"

    def __init__(self, message: str = "", **details: Any):
        super().__init__(message or self.code)
        self.message = message or self.code
        self.details = details


class Unauthorized(AppError):
    status, code = 401, "UNAUTHORIZED"


class Forbidden(AppError):
    status, code = 403, "FORBIDDEN"


class NotFound(AppError):
    status, code = 404, "NOT_FOUND"


class Invalid(AppError):
    status, code = 422, "INVALID"


class Conflict(AppError):
    status, code = 409, "CONFLICT"


class CapacityExceeded(Conflict):
    code = "CAPACITY_EXCEEDED"


class DuplicateBooking(Conflict):
    code = "DUPLICATE_BOOKING"


class DuplicateRequest(Conflict):
    """The same Idempotency-Key was already used: the request is ignored."""

    code = "DUPLICATE_REQUEST"


class InvalidTransition(Conflict):
    code = "INVALID_TRANSITION"


class BookingExpired(Conflict):
    code = "BOOKING_EXPIRED"


class RepositoryUnavailable(AppError):
    """Raise this from a real repository when its database cannot be reached.
    The API answers 503 and names the database; the cache is the exception: it is skipped instead."""

    status, code = 503, "SERVICE_UNAVAILABLE"
