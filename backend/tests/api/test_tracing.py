"""TRACE_REQUESTS: the journey of a request is logged when it is on, and nothing is logged when it is off."""

from __future__ import annotations

import logging

from app import tracing

from ..conftest import Api


class Lines(logging.Handler):
    def __init__(self):
        super().__init__()
        self.lines: list[str] = []

    def emit(self, record):
        self.lines.append(record.getMessage())


def test_a_request_is_traced_from_the_route_to_the_repository_and_back(world: Api):
    lines = Lines()
    tracing.log.addHandler(lines)
    tracing.log.setLevel(logging.INFO)
    tracing.enabled = True
    tracing.request_id.set("abc123")
    try:
        world.client.get(f"/sites/{world.site}", headers=world.h(world.admin))
    finally:
        tracing.enabled = False
        tracing.log.removeHandler(lines)

    journey = " ".join(lines.lines)
    assert "-> SiteService.get" in journey
    assert "-> InMemoryCollection.get" in journey
    assert "<- SiteService.get" in journey


def test_nothing_is_traced_while_it_is_off(world: Api):
    lines = Lines()
    tracing.log.addHandler(lines)
    tracing.log.setLevel(logging.INFO)
    try:
        world.client.get(f"/sites/{world.site}", headers=world.h(world.admin))
    finally:
        tracing.log.removeHandler(lines)

    assert lines.lines == []
