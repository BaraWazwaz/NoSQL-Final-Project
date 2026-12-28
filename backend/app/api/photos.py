from __future__ import annotations

import re
import uuid

from fastapi import APIRouter, Response, UploadFile, status

from ..errors import Forbidden, Invalid, NotFound
from ..models.common import PhotoMeta
from ..models.entities import Account
from ..models.enums import Role
from ..services.helpers import actor_has_role
from .dependencies import Actor, AppServicesDep

router = APIRouter()
TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
FILENAME = re.compile(r"[0-9a-f]{32}\.(jpg|png|webp)")  # the names given on upload, so nobody can ask for another file
MAX_BYTES = 5 * 1024 * 1024


@router.post(
    "/photos",
    tags=["Photos"],
    response_model=PhotoMeta,
    summary="Upload an image (jpg, png, webp, up to 5 MB); put the returned url in a form's photo_urls",
)
def upload_photo(file: UploadFile, services: AppServicesDep, actor: Actor):
    content = checked_image(file)
    name = uuid.uuid4().hex + TYPES[file.content_type]  # type: ignore[index]
    return services.context.repositories.photos.store_photo(name, content, actor.id)


def checked_image(file: UploadFile) -> bytes:
    """The bytes of an upload that is a small jpg, png or webp."""
    if file.content_type not in TYPES:
        raise Invalid("Only jpg, png and webp images are accepted")
    content = file.file.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        raise Invalid("The image is larger than 5 MB")
    return content


def owned(filename: str, services: AppServicesDep, actor: Account) -> str:
    """The uploader of a file, once the actor is allowed to change it: the uploader, the desk and the admin."""
    owner = services.context.repositories.photos.photo_owner(filename) if FILENAME.fullmatch(filename) else None
    if owner is None:
        raise NotFound("Photo not found")
    if owner != actor.id and not actor_has_role(actor, Role.DESK):
        raise Forbidden("Only the uploader or the staff can change this photo")
    return owner


@router.get(
    "/media/{filename}",
    tags=["Photos"],
    response_class=Response,
    summary="An uploaded image; public (no account needed), so that <img src> works",
)
def get_photo(filename: str, services: AppServicesDep):
    content = services.context.repositories.photos.load_photo(filename) if FILENAME.fullmatch(filename) else None
    if content is None:
        raise NotFound("Photo not found")
    media_type = next(kind for kind, ending in TYPES.items() if filename.endswith(ending))
    headers = {"Cache-Control": "public, max-age=300", "X-Content-Type-Options": "nosniff"}
    return Response(content, media_type=media_type, headers=headers)


@router.put(
    "/media/{filename}",
    tags=["Photos"],
    response_model=PhotoMeta,
    summary="Replace the image behind a url with another one (same url): its uploader, desk and admin",
)
def replace_photo(filename: str, file: UploadFile, services: AppServicesDep, actor: Actor):
    owner = owned(filename, services, actor)
    if not filename.endswith(TYPES.get(file.content_type or "", "?")):
        raise Invalid("The new image must be of the same type as the old one")
    photos = services.context.repositories.photos
    photos.delete_photo(filename)
    return photos.store_photo(filename, checked_image(file), owner)  # the uploader stays the owner


@router.delete(
    "/media/{filename}",
    tags=["Photos"],
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an image: its uploader, desk and admin. Forms that still point to its url show a broken image",
)
def delete_photo(filename: str, services: AppServicesDep, actor: Actor):
    owned(filename, services, actor)
    services.context.repositories.photos.delete_photo(filename)
