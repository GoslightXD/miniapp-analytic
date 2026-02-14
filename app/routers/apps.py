from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional

from app.core.db import get_db
from app.models import AppItem, AppType, User

router = APIRouter(prefix="/apps", tags=["apps"])


@router.get("")
async def list_apps(
    type: Optional[AppType] = None,
    category: Optional[str] = None,
    limit: int = Query(50, le=100),
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    stmt = select(AppItem).order_by(AppItem.created_at.desc())

    if type:
        stmt = stmt.where(AppItem.type == type)
    if category:
        stmt = stmt.where(AppItem.category == category)

    res = await db.execute(stmt.limit(limit).offset(offset))
    apps = res.scalars().all()

    # адаптер под фронт
    return [
        {
            "id": a.id,
            "name": a.title,
            "category": a.category,
            "icon": a.icon_url,
            "rating": a.rating,
        }
        for a in apps
    ]


@router.get("/{app_id}")
async def get_app(app_id: int, db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(AppItem).where(AppItem.id == app_id))
    a = res.scalar_one_or_none()
    if not a:
        raise HTTPException(404, "App not found")
    return {
        "id": a.id,
        "name": a.title,
        "category": a.category,
        "icon": a.icon_url,
        "rating": a.rating,
    }



@router.post("")
async def create_app(
    data: dict,
    db: AsyncSession = Depends(get_db),
):
    app = AppItem(
        type=AppType(data["type"]),
        title=data["title"],
        description=data.get("description"),
        url=data.get("url"),
        bot_username=data.get("bot_username"),
    )
    db.add(app)
    await db.commit()
    await db.refresh(app)
    return app
