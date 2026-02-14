from fastapi import APIRouter, Query, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import date, timedelta

from app.core.db import get_db
from app.models import Visit, AppItem, AppType

router = APIRouter(prefix="/leaderboard", tags=["leaderboard"])


PERIODS = {
    "day": 1,
    "week": 7,
    "month": 30,
}


@router.get("")
async def leaderboard(
    period: str = Query("week", enum=["day", "week", "month"]),
    type: AppType | None = None,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
):
    days = PERIODS[period]
    since = date.today() - timedelta(days=days)

    stmt = (
        select(
            AppItem.id,
            AppItem.title,
            AppItem.type,
            func.count(Visit.id).label("visits"),
        )
        .join(Visit, Visit.app_id == AppItem.id)
        .where(Visit.day >= since)
        .group_by(AppItem.id)
        .order_by(func.count(Visit.id).desc())
        .limit(limit)
    )

    if type:
        stmt = stmt.where(AppItem.type == type)

    res = await db.execute(stmt)
    return [
        {
            "id": r.id,
            "title": r.title,
            "type": r.type,
            "visits": r.visits,
        }
        for r in res.all()
    ]
