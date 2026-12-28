"""An optional trace of the journey of each request: which service and which repository method it goes through, and how long each took.

Off by default. Start the backend with TRACE_REQUESTS=true (in backend/.env) to see lines like

    TRACE [3f9a1c] GET /tours/tour_1
    TRACE [3f9a1c]   -> TourService.get_tour
    TRACE [3f9a1c]     -> FirestoreTourRepository.get
    TRACE [3f9a1c]     <- FirestoreTourRepository.get 12.4 ms
    TRACE [3f9a1c]   <- TourService.get_tour 13.1 ms
    TRACE [3f9a1c] 200 14.0 ms

Services and repositories are marked with the `@traced` class decorator, which wraps their public methods.
"""

from __future__ import annotations

import functools
import inspect
import logging
import time
from contextvars import ContextVar

from . import monitor

log = logging.getLogger("trace")
enabled = False
request_id: ContextVar[str] = ContextVar("request_id", default="-")
depth: ContextVar[int] = ContextVar("depth", default=0)


def turn_on() -> None:
    """Make the trace lines appear on the console, next to the server's own logs."""
    global enabled
    enabled = True
    if log.handlers:
        return
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("TRACE %(message)s"))
    log.addHandler(handler)
    log.setLevel(logging.INFO)
    log.propagate = False


def write(message: str, level: int = 0) -> None:
    log.info("[%s] %s%s", request_id.get(), "  " * level, message)


def traced(cls):
    """Class decorator: every public method of the class writes a line when it starts and one when it ends (or fails)."""
    database = monitor.database_of(cls.__module__)
    for name, method in list(vars(cls).items()):
        if not name.startswith("_") and inspect.isfunction(method):
            wrapped = trace_method(cls.__name__, name, method)
            setattr(
                cls,
                name,
                noted(database, f"{cls.__name__}.{name}", wrapped)
                if database and name != "ping" and name not in monitor.NOT_REQUESTS
                else wrapped,
            )
    return cls


def noted(database: str, label: str, method):
    """Also tell the monitor about every call (the System page; the health checks are left out so the page's own checks do not fill it)."""

    @functools.wraps(method)
    def run(*args, **kwargs):
        if monitor.quiet.get():
            return method(*args, **kwargs)
        started, ok = time.perf_counter(), True
        try:
            return method(*args, **kwargs)
        except Exception:
            ok = False
            raise
        finally:
            monitor.note(database, label, started, ok)

    return run


def trace_method(class_name: str, method_name: str, method):
    label = f"{class_name}.{method_name}"

    @functools.wraps(method)
    def run(*args, **kwargs):
        if not enabled or request_id.get() == "-":  # outside a request (the sample data on start) nothing is traced
            return method(*args, **kwargs)
        level = depth.get()
        write(f"-> {label}", level)
        depth.set(level + 1)
        started = time.perf_counter()
        outcome = "<-"
        try:
            return method(*args, **kwargs)
        except Exception as error:
            outcome = f"!! {type(error).__name__}"
            raise
        finally:
            depth.set(level)
            write(f"{outcome} {label} {(time.perf_counter() - started) * 1000:.1f} ms", level)

    return run
