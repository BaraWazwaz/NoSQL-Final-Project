from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, status

from ..models.entities import Review
from ..models.enums import ReviewTarget, Sentiment
from .dependencies import Actor, AppServicesDep
from .forms import ReviewFormData, ReviewPatchFormData

router = APIRouter()


@router.get(
    "/reviews",
    tags=["Reviews"],
    response_model=list[Review],
    summary="Newest first; filter by one of target_id (a tour, site, guide or guesthouse), target_type, sentiment; from_date and to_date bound the writing",
    description="`sentiment_score` is filled only for analysts and admins; everybody else gets null.",
)
def list_reviews(
    services: AppServicesDep,
    actor: Actor,
    target_id: str | None = None,
    target_type: ReviewTarget | None = None,
    sentiment: Sentiment | None = None,
    from_date: datetime | None = None,
    to_date: datetime | None = None,
):
    return services.reviews.list_reviews(actor, target_id, target_type, sentiment, from_date, to_date)


@router.post(
    "/reviews",
    tags=["Reviews"],
    response_model=Review,
    status_code=status.HTTP_201_CREATED,
    summary="Review something you attended",
)
def create_review(body: ReviewFormData, services: AppServicesDep, actor: Actor):
    return _hide(services.reviews.create(body.to_in(), actor), actor)


@router.patch("/reviews/{id}", tags=["Reviews"], response_model=Review, summary="Edit your own review")
def edit_review(id: str, body: ReviewPatchFormData, services: AppServicesDep, actor: Actor):
    return _hide(services.reviews.update(id, body.rating, body.text, actor), actor)


@router.delete(
    "/reviews/{id}", tags=["Reviews"], status_code=status.HTTP_204_NO_CONTENT, summary="The author, or the desk"
)
def delete_review(id: str, services: AppServicesDep, actor: Actor):
    services.reviews.delete(id, actor)


def _hide(review: Review, actor) -> Review:
    review.sentiment_score = None  # the author is a visitor: no number
    return review
