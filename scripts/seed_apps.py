import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import asyncio
from sqlalchemy import select

from app.core.db import SessionLocal
from app.models import AppItem, AppType

APPS = [
    {"id": 1, "name": "Hamster Kombat", "category": "Игры", "icon": "https://api.dicebear.com/7.x/shapes/svg?seed=1", "rating": 4.9},
    {"id": 2, "name": "Wallet", "category": "Финансы", "icon": "https://api.dicebear.com/7.x/shapes/svg?seed=wallet", "rating": 4.8},
    {"id": 3, "name": "Crypto Bot", "category": "Утилиты", "icon": "https://api.dicebear.com/7.x/shapes/svg?seed=bot", "rating": 4.7},
    {"id": 4, "name": "Dogs", "category": "Игры", "icon": "https://api.dicebear.com/7.x/shapes/svg?seed=dogs", "rating": 4.5},
]

def guess_type(name: str) -> AppType:
    return AppType.bot if "bot" in name.lower() else AppType.miniapp

async def main():
    async with SessionLocal() as db:
        for item in APPS:
            # не дублировать по title
            exists = await db.execute(select(AppItem).where(AppItem.title == item["name"]))
            if exists.scalar_one_or_none():
                continue

            app = AppItem(
                type=guess_type(item["name"]),
                title=item["name"],
                category=item["category"],
                icon_url=item["icon"],
                rating=item["rating"],
            )
            db.add(app)

        await db.commit()
    print("Seed done")

if __name__ == "__main__":
    asyncio.run(main())
