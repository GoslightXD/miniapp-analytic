import json
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.config import settings
from app.core.db import get_db
from app.core.telegram_auth import verify_telegram_init_data
from app.core.security import create_access_token
from app.models import User

router = APIRouter(prefix="/auth", tags=["auth"])

class AuthIn(BaseModel):
    init_data: str

@router.post("/telegram")
async def auth_telegram(payload: AuthIn, db: AsyncSession = Depends(get_db)):
    try:
        data = verify_telegram_init_data(payload.init_data, settings.BOT_TOKEN)
        tg_user = json.loads(data["user"])
    except Exception as e:
        raise HTTPException(status_code=401, detail=str(e))

    tg_id = int(tg_user["id"])
    q = await db.execute(select(User).where(User.tg_id == tg_id))
    user = q.scalar_one_or_none()
    if not user:
        user = User(
            tg_id=tg_id,
            username=tg_user.get("username"),
            first_name=tg_user.get("first_name"),
            last_name=tg_user.get("last_name"),
        )
        db.add(user)
        await db.commit()

    token = create_access_token(str(tg_id))
    return {"access_token": token, "user": {"tg_id": tg_id, "username": user.username}}
