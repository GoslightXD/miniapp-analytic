from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.models import AppType
from app.services.search_service import search_apps

router = APIRouter(tags=["search"])

@router.get("/search")
async def search(
    q: str = Query(..., min_length=1),
    type: AppType | None = Query(None),
    category: str | None = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    sort: str = Query("relevance", pattern="^(relevance|rating|new)$"),
    db: AsyncSession = Depends(get_db),
):
    offset = (page - 1) * limit
    items = await search_apps(db, q=q, type_=type, category=category, limit=limit, offset=offset, sort=sort)
    return items
