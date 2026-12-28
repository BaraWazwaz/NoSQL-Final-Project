"""Uploaded photos in Firestore."""

from __future__ import annotations

from typing import Any

from google.api_core.retry import Retry
from google.cloud import firestore

from ...tracing import traced
from ...models.common import PhotoMeta
from .. import abstract
from .documents import CALL, firestore_errors


@traced
class FirestorePhotoRepository(abstract.PhotoRepository):
    """Files kept as documents of up to 1 MB, "<filename>.0", "<filename>.1" and so on: Firebase Storage would be the place for
    them, but it needs a billing account."""

    name = "photos"
    PART = 1_000_000  # bytes; Firestore refuses documents over 1 MiB
    UPLOAD: dict[str, Any] = {"retry": Retry(timeout=60), "timeout": 60}

    def __init__(self, client: firestore.Client) -> None:
        self.client, self.collection = client, client.collection(self.name)

    @firestore_errors()
    def store_photo(self, filename, content, owner_id):
        parts = [content[i : i + self.PART] for i in range(0, len(content), self.PART)] or [b""]
        for n in reversed(range(len(parts))):  # part 0 last: until it is there the photo does not exist
            document = {"content": parts[n], "parts": len(parts)}
            if n == 0:  # the uploader and the facts about the file live in the first part
                document |= {"owner_id": owner_id, "size": len(content), "created_at": firestore.SERVER_TIMESTAMP}
            self.collection.document(f"{filename}.{n}").set(document, **self.UPLOAD)
        return PhotoMeta(url=f"/media/{filename}")

    @firestore_errors()
    def photo_owner(self, filename):
        first = self.collection.document(f"{filename}.0").get(field_paths=["owner_id"], **CALL)
        return first.get("owner_id") if first.exists else None

    @firestore_errors()
    def delete_photo(self, filename):
        first = self.collection.document(f"{filename}.0").get(field_paths=["parts"], **CALL)
        for n in reversed(range(first.get("parts") if first.exists else 0)):  # part 0 last, as when storing
            self.collection.document(f"{filename}.{n}").delete()

    @firestore_errors()
    def load_photo(self, filename):
        first = self.collection.document(f"{filename}.0").get(**CALL)
        if not first.exists:
            return None
        names = [f"{filename}.{n}" for n in range(1, first.get("parts"))]
        documents = [self.collection.document(n) for n in names]
        rest = {s.id: s.get("content") for s in self.client.get_all(documents, **self.UPLOAD)} if names else {}
        return b"".join([first.get("content"), *(rest[n] for n in names)])
