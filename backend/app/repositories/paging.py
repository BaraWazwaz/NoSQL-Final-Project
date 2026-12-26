"""The one way every repository cuts a page out of a list."""

from __future__ import annotations

from typing import TypeVar

Row = TypeVar("Row")


def slice_page(rows: list[Row], limit: int, offset: int) -> list[Row]:
    """`limit` rows, after skipping `offset` of them."""
    return rows[offset : offset + limit]
