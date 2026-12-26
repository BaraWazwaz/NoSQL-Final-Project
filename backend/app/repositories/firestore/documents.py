"""Reading and writing documents: what all six collections share."""

from __future__ import annotations

import logging
import random
import re
import time
from collections.abc import Callable
from contextlib import contextmanager, suppress
from datetime import datetime
from operator import attrgetter
from typing import Any, Generic, TypeVar
from google.api_core import exceptions as google_errors
from google.api_core.retry import Retry
from google.cloud import firestore
from google.cloud.firestore_v1.base_query import FieldFilter
from pydantic import TypeAdapter

from ...errors import RepositoryUnavailable
from ...models.common import Entity
from ...models.entities import to_document


log = logging.getLogger(__name__)


T = TypeVar("T", bound=Entity)


CALL: dict[str, Any] = {
    "retry": Retry(timeout=10),
    "timeout": 10,
}  # seconds; the library's own default keeps a request waiting for up to 5 minutes


POSSIBLE_ID = re.compile(
    r"(?!\.\.?$|__.*__$)[^/]{1,300}"
)  # ids come from requests too: Firestore raises on the others instead of finding nothing


@contextmanager
def firestore_errors():
    """Firestore cannot be reached -> RepositoryUnavailable (503). Mistakes such as a missing permission stay as they are."""
    try:
        yield
    except (google_errors.ServiceUnavailable, google_errors.DeadlineExceeded, google_errors.RetryError) as error:
        log.warning("Firestore: %s", error)
        raise RepositoryUnavailable("Firestore is unreachable") from error


class FirestoreCollection(Generic[T]):
    """What all six collections share."""

    name: str
    adapter: TypeAdapter

    def __init__(self, client: firestore.Client) -> None:
        self.client, self.collection = client, client.collection(self.name)

    def from_stored_document(self, snapshot) -> T:
        return self.adapter.validate_python(snapshot.to_dict())

    def to_stored_document(self, entity: T) -> dict:
        return to_document(entity) | {field: value for field, value in entity if isinstance(value, datetime)}

    # ---------------------------------------------------------------- by id
    def get(self, id: str) -> T | None:
        return next(iter(self.get_many_by_ids([id])), None)

    @firestore_errors()
    def get_many_by_ids(self, ids: list[str]) -> list[T]:
        references = [self.collection.document(i) for i in dict.fromkeys(ids) if POSSIBLE_ID.fullmatch(i)]
        found = (
            {s.id: self.from_stored_document(s) for s in self.client.get_all(references, **CALL) if s.exists}
            if references
            else {}
        )
        return [found[i] for i in ids if i in found]

    @firestore_errors()
    def insert_or_replace(self, entity: T, /) -> None:
        self.collection.document(entity.id).set(self.to_stored_document(entity), **CALL)

    @firestore_errors()
    def delete(self, id: str) -> None:
        self.collection.document(id).delete(**CALL)

    @firestore_errors()
    def add_reference(self, id: str, path: str) -> None:
        with suppress(google_errors.NotFound):
            self.collection.document(id).update({"referenced_at": firestore.ArrayUnion([path])}, **CALL)

    @firestore_errors()
    def update_atomically(self, id: str, edit: Callable[[T | None], T | None]) -> T | None:
        """Atomic read, `edit` and write of one document: the write only counts if the document is still the one that was read, otherwise
        everything is done again on the new one. `edit` returns what to store (None: nothing) or raises to give up. Used for bookings, so
        two visitors never take the last seat."""
        ref = self.collection.document(id)
        for _ in range(100):  # a failed round means that somebody else's write succeeded, so this ends
            snapshot = ref.get(**CALL)
            changed = edit(self.from_stored_document(snapshot) if snapshot.exists else None)
            if changed is None:
                return None
            try:
                ref.update(
                    self.to_stored_document(changed),
                    option=self.client.write_option(last_update_time=snapshot.update_time),
                    **CALL,
                )
                return changed
            except (
                google_errors.FailedPrecondition,
                google_errors.NotFound,
                google_errors.Aborted,
            ):  # changed or deleted meanwhile
                time.sleep(random.uniform(0, 0.05))
        raise RepositoryUnavailable("Firestore: too many changes to the same document")

    # -------------------------------------------------------------- queries
    def where(self, *filters: tuple[str, str, Any]):
        """(field, operator, value) triples, ANDed. A value of None means "not asked for"."""
        query = self.collection
        for field, op, value in filters:
            if value is not None:
                query = query.where(filter=FieldFilter(field, op, value))
        return query

    @firestore_errors()
    def find_documents(
        self,
        *filters: tuple[str, str, Any],
        limit: int | None = None,
        offset: int = 0,
        sort: str | Callable[[T], Any] | None = None,
        descending: bool = False,
        filter_in_python: Callable[[T], bool] | None = None,
    ) -> list[T]:
        """Firestore applies `filters`, and sorts and pages when it can. It cannot when there is
        * `filter_in_python`, a condition it does not have ("contains", ignoring case), or `sort` as a function (the name in one language);
        * a filter together with a sort: every such combination needs a composite index made by hand in the Firebase console.
        Then the documents matching `filters` are read, and the rest happens here."""
        if any(op == "in" and value is not None and not value for _, op, value in filters):
            return []  # "one of nothing" matches nothing; Firestore refuses the question
        query = self.where(*filters)
        filtered = any(value is not None for *_, value in filters)
        if filter_in_python is None and (sort is None or (isinstance(sort, str) and not filtered)):
            if sort:
                query = query.order_by(
                    sort, direction=firestore.Query.DESCENDING if descending else firestore.Query.ASCENDING
                )
            query = query.offset(offset) if offset else query
            query = query.limit(limit) if limit is not None else query
            return [self.from_stored_document(s) for s in query.get(**CALL)]
        rows = [
            row
            for row in map(self.from_stored_document, query.get(**CALL))
            if filter_in_python is None or filter_in_python(row)
        ]  # by document id
        if sort:
            rows.sort(key=attrgetter(sort) if isinstance(sort, str) else sort, reverse=descending)
        return rows[offset : None if limit is None else offset + limit]
