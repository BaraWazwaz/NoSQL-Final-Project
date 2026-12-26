from __future__ import annotations

import uuid

from fastapi import APIRouter, UploadFile

from ..errors import Invalid
from ..models.common import PhotoMeta
from .dependencies import Actor, AppServicesDep

router = APIRouter()
TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
MAX_BYTES = 5 * 1024 * 1024


@router.post(
    "/photos",
    tags=["Photos"],
    response_model=PhotoMeta,
    summary="Upload an image (jpg, png, webp, up to 5 MB); put the returned url in a form's photo_urls",
)
async def upload_photo(file: UploadFile, services: AppServicesDep, _: Actor):
    if file.content_type not in TYPES:
        raise Invalid("Only jpg, png and webp images are accepted")
    content = await file.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        raise Invalid("The image is larger than 5 MB")
    return services.context.repositories.photos.store_photo(uuid.uuid4().hex + TYPES[file.content_type], content)
