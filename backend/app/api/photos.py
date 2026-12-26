from __future__ import annotations

import re
import uuid

from fastapi import APIRouter, Response, UploadFile

from ..errors import Invalid, NotFound
from ..models.common import PhotoMeta
from .deps import Actor, C

router = APIRouter(tags=["photos"])
TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
FILENAME = re.compile(r"[0-9a-f]{32}\.(jpg|png|webp)")  # the names given below, so nobody can ask for another file
MAX_BYTES = 5 * 1024 * 1024


@router.post("/photos", response_model=PhotoMeta, summary="Upload an image (jpg, png, webp, up to 5 MB); put the returned url in a form's photo_urls")
def upload_photo(file: UploadFile, c: C, _: Actor):
    if file.content_type not in TYPES:
        raise Invalid("Only jpg, png and webp images are accepted")
    content = file.file.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        raise Invalid("The image is larger than 5 MB")
    return c.ctx.r.photos.save(uuid.uuid4().hex + TYPES[file.content_type], content)


@router.get("/media/{filename}", response_class=Response, summary="An uploaded image; public, so that <img src> works")
def get_photo(filename: str, c: C):
    if not FILENAME.fullmatch(filename) or (content := c.ctx.r.photos.load(filename)) is None:
        raise NotFound("Photo not found")
    media_type = next(kind for kind, ending in TYPES.items() if filename.endswith(ending))
    # a file never changes, so browsers keep it instead of asking again
    return Response(content, media_type=media_type, headers={"Cache-Control": "public, max-age=31536000, immutable", "X-Content-Type-Options": "nosniff"})
