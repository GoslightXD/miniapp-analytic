from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timedelta

from app.core.db import get_db
from app.models import Visit, User

router = APIRouter(prefix="/apps", tags=["visits"])


@router.post("/{app_id}/visit")
async def register_visit(
    app_id: int,
    db: AsyncSession = Depends(get_db),
):
    # анти-накрутка: не чаще 10 минут
    stmt = select(Visit).where(
        Visit.app_id == app_id,
        Visit.ts > datetime.utcnow() - timedelta(minutes=10),
    )
    res = await db.execute(stmt)
    if res.first():
        return {"ok": True, "skipped": True}

    visit = Visit(app_id=app_id)
    db.add(visit)
    await db.commit()
    return {"ok": True}
