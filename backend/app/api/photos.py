from __future__ import annotations

import uuid

from fastapi import APIRouter, UploadFile

from ..errors import Invalid
from ..models.common import PhotoMeta
from .deps import Actor, C

router = APIRouter(tags=["photos"])
TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
MAX_BYTES = 5 * 1024 * 1024


@router.post("/photos", response_model=PhotoMeta, summary="Upload an image (jpg, png, webp, up to 5 MB); put the returned url in a form's photo_urls")
async def upload_photo(file: UploadFile, c: C, _: Actor):
    if file.content_type not in TYPES:
        raise Invalid("Only jpg, png and webp images are accepted")
    content = await file.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        raise Invalid("The image is larger than 5 MB")
    return c.ctx.r.photos.save(uuid.uuid4().hex + TYPES[file.content_type], content)
