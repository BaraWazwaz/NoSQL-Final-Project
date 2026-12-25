from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, status

from ..models.common import Page
from ..models.entities import ReviewView
from ..models.enums import ReviewTarget, Sentiment
from .deps import Actor, C, Paging
from .forms import ReviewFormData, ReviewPatchFormData

router = APIRouter(tags=["reviews"])


@router.get("/reviews", response_model=Page[ReviewView], summary="Filter by target and sentiment; sort newest, oldest, positive or negative")
def list_reviews(c: C, _: Actor, page: Paging, target_type: ReviewTarget | None = None, target_id: str | None = None,
                 sentiment: Sentiment | None = None, sort: Literal["newest", "oldest", "positive", "negative"] = "newest" ):
    return c.reviews.list(target_type, target_id, sentiment, sort, page.limit, page.offset)


@router.post("/reviews", response_model=ReviewView, status_code=status.HTTP_201_CREATED,
             summary="Review a target of a booking you attended; the sentiment is deduced from the text")
def create_review(body: ReviewFormData, c: C, actor: Actor):
    return c.reviews.create(body.to_in(), actor)


@router.patch("/reviews/{id}", response_model=ReviewView)
def edit_review(id: str, body: ReviewPatchFormData, c: C, actor: Actor):
    return c.reviews.update(id, body.to_in(), actor)


@router.delete("/reviews/{id}", status_code=status.HTTP_204_NO_CONTENT, summary="The author, or Desk (any review)")
def delete_review(id: str, c: C, actor: Actor):
    c.reviews.delete(id, actor)
