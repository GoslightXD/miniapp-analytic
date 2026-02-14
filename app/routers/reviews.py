from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.anon import make_author_key
from app.core.db import get_db
from app.models import AppItem, Review

router = APIRouter(prefix="/apps", tags=["reviews"])


class ReviewIn(BaseModel):
    rating: float = Field(..., ge=1, le=5)
    text: str | None = Field(None, max_length=2000)


@router.post("/{app_id:int}/reviews")
async def create_review(
    app_id: int,
    payload: ReviewIn,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    # проверить, что app существует
    app = await db.get(AppItem, app_id)
    if not app:
        raise HTTPException(status_code=404, detail="App not found")

    author_key = make_author_key(request, app_id)

    # запрет: больше одного отзыва
    res = await db.execute(
        select(Review).where(Review.app_id == app_id, Review.author_key == author_key)
    )
    if res.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="You already left a review for this app")

    review = Review(
        app_id=app_id,
        author_key=author_key,
        rating=float(payload.rating),
        text=payload.text,
    )
    db.add(review)
    await db.commit()
    await db.refresh(review)

    # возвращаем без author_key
    return {
        "id": review.id,
        "app_id": review.app_id,
        "rating": review.rating,
        "text": review.text,
        "created_at": review.created_at,
    }


@router.get("/{app_id:int}/reviews")
async def list_reviews(
    app_id: int,
    page: int = 1,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
):
    if page < 1:
        page = 1
    if limit < 1:
        limit = 20
    if limit > 100:
        limit = 100

    offset = (page - 1) * limit
    res = await db.execute(
        select(Review)
        .where(Review.app_id == app_id)
        .order_by(Review.id.desc())
        .limit(limit)
        .offset(offset)
    )
    items = res.scalars().all()
    return [
        {"id": r.id, "app_id": r.app_id, "rating": r.rating, "text": r.text, "created_at": r.created_at}
        for r in items
    ]
