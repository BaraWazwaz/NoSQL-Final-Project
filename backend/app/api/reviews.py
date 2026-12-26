from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, status

from ..models.common import Page
from ..models.entities import Review
from ..models.enums import ReviewTarget, Sentiment
from .dependencies import Actor, AppServicesDep, Paging
from .forms import ReviewFormData, ReviewPatchFormData

router = APIRouter(tags=["reviews"])


@router.get(
    "/reviews",
    response_model=Page[Review],
    summary="Filter by target and sentiment; sort newest, oldest, positive, negative",
    description="`sentiment_score` is filled only for analysts and admins; everybody else gets null.",
)
def list_reviews(
    services: AppServicesDep,
    actor: Actor,
    page: Paging,
    target_type: ReviewTarget | None = None,
    target_id: str | None = None,
    sentiment: Sentiment | None = None,
    sort: Literal["newest", "oldest", "positive", "negative"] = "newest",
):
    return services.reviews.list_page(actor, target_type, target_id, sentiment, sort, page.limit, page.offset)


@router.post(
    "/reviews", response_model=Review, status_code=status.HTTP_201_CREATED, summary="Review something you attended"
)
def create_review(body: ReviewFormData, services: AppServicesDep, actor: Actor):
    return _hide(services.reviews.create(body.to_in(), actor), actor)


@router.patch("/reviews/{id}", response_model=Review)
def edit_review(id: str, body: ReviewPatchFormData, services: AppServicesDep, actor: Actor):
    return _hide(services.reviews.update(id, body.rating, body.text, actor), actor)


@router.delete("/reviews/{id}", status_code=status.HTTP_204_NO_CONTENT, summary="The author, or the desk")
def delete_review(id: str, services: AppServicesDep, actor: Actor):
    services.reviews.delete(id, actor)


def _hide(review: Review, actor) -> Review:
    review.sentiment_score = None  # the author is a visitor: no number
    return review
