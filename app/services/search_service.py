from __future__ import annotations

from sqlalchemy import select, or_, case, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AppItem, AppType


def _score_expr(q: str):
    ql = q.lower()
    # простая релевантность: точное совпадение/начало/вхождение в title
    return case(
        (AppItem.title.ilike(ql), 100),
        (AppItem.title.ilike(f"{ql}%"), 80),
        (AppItem.title.ilike(f"%{ql}%"), 60),
        (AppItem.description.ilike(f"%{ql}%"), 30),
        else_=0,
    )


async def search_apps(
    db: AsyncSession,
    q: str,
    type_: AppType | None = None,
    category: str | None = None,
    limit: int = 20,
    offset: int = 0,
    sort: str = "relevance",
):
    q = (q or "").strip()
    if not q:
        return []

    pattern = f"%{q}%"

    filters = [
        or_(
            AppItem.title.ilike(pattern),
            AppItem.description.ilike(pattern),
            AppItem.category.ilike(pattern),
            AppItem.bot_username.ilike(pattern),
        )
    ]
    if type_:
        filters.append(AppItem.type == type_)
    if category:
        filters.append(AppItem.category == category)

    stmt = select(AppItem).where(*filters)

    if sort == "rating":
        stmt = stmt.order_by(desc(AppItem.rating.nullslast()))
    elif sort == "new":
        stmt = stmt.order_by(desc(AppItem.created_at))
    else:  # relevance
        stmt = stmt.order_by(desc(_score_expr(q)), desc(AppItem.rating.nullslast()), desc(AppItem.created_at))

    stmt = stmt.limit(limit).offset(offset)

    res = await db.execute(stmt)
    return res.scalars().all()
