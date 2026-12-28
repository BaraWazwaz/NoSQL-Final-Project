"""Searching a text by the start of one of its words, the one text search Firestore can do (with an array of the starts)."""

from __future__ import annotations

import re


def words_of(text: str) -> list[str]:
    """The words of a text, lowercase, in Arabic or English."""
    return re.findall(r"\w+", text.casefold())


def prefixes_of(text: str) -> list[str]:
    """Every start of every word: "Bethlehem" gives b, be, bet and so on. Stored next to the text, so Firestore can find it."""
    return sorted({word[:length] for word in words_of(text) for length in range(1, len(word) + 1)})


def some_word_starts_with(text: str, typed: str) -> bool:
    """The same question for a text in memory."""
    typed = typed.casefold().strip()
    return any(word.startswith(typed) for word in words_of(text))
