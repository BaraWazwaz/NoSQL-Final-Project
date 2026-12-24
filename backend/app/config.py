"""Runtime settings, read from environment variables (and backend/.env)."""
from __future__ import annotations

import os
from dataclasses import dataclass

try:  # python-dotenv ships with uvicorn[standard]
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    load_dotenv = None


def _bool(name: str, default: bool) -> bool:
    return os.environ.get(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    # Which implementation backs each controller. "memory" works with no setup.
    # Teammates register new names in app/controllers/registry.py.
    document_store: str = "memory"
    cache: str = "memory"
    analytics: str = "memory"
    search: str = "memory"

    seed_on_start: bool = False
    cors_origins: tuple[str, ...] = ("http://localhost:3000",)

    # Business rules (documented in docs/DESIGN.md)
    pending_payment_ttl_minutes: int = 20
    full_refund_hours_before_start: int = 48
    sweep_interval_seconds: int = 30
    session_ttl_seconds: int = 1800

    @classmethod
    def from_env(cls) -> "Settings":
        if load_dotenv:
            load_dotenv(override=False)
        e = os.environ.get
        return cls(
            document_store=e("DOCUMENT_STORE", "memory"),
            cache=e("CACHE", "memory"),
            analytics=e("ANALYTICS", "memory"),
            search=e("SEARCH", "memory"),
            seed_on_start=_bool("SEED_ON_START", False),
            cors_origins=tuple(o.strip() for o in e("CORS_ORIGINS", "http://localhost:3000").split(",") if o.strip()),
            pending_payment_ttl_minutes=int(e("PENDING_PAYMENT_TTL_MINUTES", "20")),
            full_refund_hours_before_start=int(e("FULL_REFUND_HOURS_BEFORE_START", "48")),
            sweep_interval_seconds=int(e("SWEEP_INTERVAL_SECONDS", "30")),
            session_ttl_seconds=int(e("SESSION_TTL_SECONDS", "1800")),
        )
