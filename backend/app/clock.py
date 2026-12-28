"""Injectable clock so booking expiry and refund rules are testable."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone


class Clock:
    def now(self) -> datetime:
        return datetime.now(timezone.utc)


class FrozenClock(Clock):
    """Test clock: stands still until `advance` is called."""

    def __init__(self, start: datetime | None = None):
        self._now = start or datetime(2026, 6, 1, 9, 0, tzinfo=timezone.utc)

    def now(self) -> datetime:
        return self._now

    def advance(self, **kwargs) -> None:
        self._now += timedelta(**kwargs)
