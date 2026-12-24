from __future__ import annotations

from fastapi import APIRouter, status


from ..models.entities import Review, ReviewIn, ReviewPatch
from ..models.enums import ReviewTarget
from .deps import Actor, C, Paging

router = APIRouter(tags=["reviews"])


@router.post("/reviews", response_model=Review, status_code=status.HTTP_201_CREATED,
             summary="Review a tour, site, guide or guesthouse covered by an ATTENDED booking (once per booking and target). "
                     "The rating is yours; whether the review is positive or negative is deduced from its text.")
def create_review(body: ReviewIn, c: C, actor: Actor):
    return c.reviews.create(body, actor)


@router.get("/reviews", summary="Reviews of one target (best first), with their average")
def list_reviews(c: C, page: Paging, target_type: ReviewTarget, target_id: str) -> dict:
    p = c.reviews.for_target(target_type, target_id, page.limit, page.offset)
    return {"summary": c.reviews.summary(target_type, target_id), **p.model_dump(mode="json")}


@router.patch("/reviews/{id}", response_model=Review)
def update_review(id: str, body: ReviewPatch, c: C, actor: Actor):
    return c.reviews.update(id, body, actor)


@router.delete("/reviews/{id}", status_code=204, summary="The author, or the desk (any review)")
def delete_review(id: str, c: C, actor: Actor):
    c.reviews.delete(id, actor)
