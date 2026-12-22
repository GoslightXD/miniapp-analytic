from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import get_current_user
from app.models import AppItem, Visit, User


router = APIRouter(prefix="/apps", tags=["visits"])
VisitSource = Literal["catalog", "search", "leaderboard", "direct", "unknown"]
DEDUP_WINDOW = timedelta(minutes=10)


@router.post("/{app_id}/visit")
async def register_visit(
    app_id: int,
    source: VisitSource = "unknown",
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if await db.get(AppItem, app_id) is None:
        raise HTTPException(status_code=404, detail="App not found")

    user_id = current_user.id

    # Serialize concurrent visit registrations for the same user.
    locked_user = await db.execute(
        select(User.id).where(User.id == user_id).with_for_update()
    )
    if locked_user.scalar_one_or_none() is None:
        raise HTTPException(status_code=401, detail="User not found")

    now = datetime.now(timezone.utc)
    recent = await db.execute(
        select(Visit.id)
        .where(
            Visit.app_id == app_id,
            Visit.user_id == user_id,
            Visit.ts > now - DEDUP_WINDOW,
        )
        .limit(1)
    )

    if recent.scalar_one_or_none() is not None:
        await db.rollback()
        return {"ok": True, "skipped": True}

    db.add(
        Visit(
            app_id=app_id,
            user_id=user_id,
            ts=now,
            day=now.date(),
            source=source,
        )
    )
    await db.commit()
    return {"ok": True, "skipped": False}
