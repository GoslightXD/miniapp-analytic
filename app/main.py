from fastapi import FastAPI, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.routers.apps import router as apps_router

from app.core.db import get_db




app = FastAPI()
app.include_router(apps_router)

@app.get("/")
async def root():
    return {"ok": True, "docs": "/docs"}

@app.get("/health/db")
async def health_db(db: AsyncSession = Depends(get_db)):
    r = await db.execute(text("select 1"))
    return {"db": r.scalar_one()}

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_ORIGIN, "http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
from app.routers.apps import router as apps_router
from app.routers.visits import router as visits_router
from app.routers.leaderboard import router as leaderboard_router
from app.routers.search import router as search_router
from app.routers.reviews import router as reviews_router

app.include_router(reviews_router)
app.include_router(apps_router)
app.include_router(visits_router)
app.include_router(leaderboard_router)
app.include_router(search_router)


