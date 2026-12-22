"""Generate reproducible synthetic activity in the dedicated demo database."""

import argparse
import asyncio
import hashlib
import math
import os
import random
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from urllib.parse import urlsplit

import asyncpg


DEMO_DB = "miniapp_analytics_demo"
CATEGORIES = ("Games", "Productivity", "Education", "Utilities", "Lifestyle", "Finance")
CATEGORY_WEIGHTS = (30, 22, 16, 14, 11, 7)
SOURCES = ("catalog", "search", "leaderboard", "direct", "unknown")


@dataclass
class Dataset:
    users: list
    apps: list
    visits: list
    reviews: list


def midnight(day: date) -> datetime:
    return datetime.combine(day, time.min, tzinfo=timezone.utc)


def build_dataset(seed: int, end_date: date, days: int, user_count: int,
                  apps_per_category: int = 10) -> Dataset:
    """Simulate registrations, repeat activity, category preferences and ratings."""
    if min(days, user_count, apps_per_category) < 1:
        raise ValueError("Counts must be positive.")
    rng = random.Random(seed)
    start = end_date - timedelta(days=days - 1)
    data = Dataset([], [], [], [])
    catalog = {}
    reviewed = set()

    for category in CATEGORIES:
        titles = [f"Demo {category} {i + 1:02d}" for i in range(apps_per_category)]
        catalog[category] = titles
        created = midnight(start - timedelta(days=7))
        for title in titles:
            kind = rng.choices(("miniapp", "bot"), weights=(75, 25))[0]
            data.apps.append((kind, title, category, created, created))

    for i in range(user_count):
        tg_id = 9_000_000_000_000 + i
        signup_day = start + timedelta(days=rng.randrange(days))
        signup = midnight(signup_day)
        data.users.append((tg_id, f"demo_user_{i + 1:04d}", signup, signup))
        if rng.random() < 0.12:
            continue  # Some registered users never open an app.

        favorite = rng.choices(CATEGORIES, weights=CATEGORY_WEIGHTS)[0]
        engagement = rng.choices((0.55, 1.0, 1.8), weights=(40, 45, 15))[0]
        age_days = (end_date - signup_day).days
        for age in range(age_days + 1):
            day = signup_day + timedelta(days=age)
            probability = min(0.9, engagement * (0.055 + 0.45 * math.exp(-age / 5)))
            if age > 0 and rng.random() >= probability:
                continue
            count = rng.choices((1, 2, 3, 4), weights=(50, 30, 15, 5))[0]
            selected = set()
            for _ in range(count):
                category = favorite if rng.random() < 0.7 else rng.choices(
                    CATEGORIES, weights=CATEGORY_WEIGHTS
                )[0]
                titles = catalog[category]
                title = rng.choices(titles, weights=[1 / (j + 1) ** 0.7 for j in range(len(titles))])[0]
                if title in selected:
                    continue
                selected.add(title)
                ts = midnight(day) + timedelta(minutes=rng.randint(8 * 60, 22 * 60))
                source = rng.choices(SOURCES, weights=(45, 28, 17, 7, 3))[0]
                data.visits.append((tg_id, title, ts, day, source))

                key = (tg_id, title)
                if key not in reviewed and rng.random() < 0.08:
                    reviewed.add(key)
                    author = hashlib.sha256(f"demo-review:{tg_id}:{title}".encode()).hexdigest()
                    rating = float(rng.choices(range(1, 6), weights=(4, 6, 15, 35, 40))[0])
                    created = ts + timedelta(minutes=rng.randint(2, 15))
                    data.reviews.append((title, author, rating, None, created))
    return data


async def write_dataset(data: Dataset) -> None:
    dsn = os.environ.get("DATABASE_URL", "").replace("postgresql+asyncpg://", "postgresql://", 1)
    if urlsplit(dsn).scheme != "postgresql" or urlsplit(dsn).path != f"/{DEMO_DB}":
        raise RuntimeError(f"Set DATABASE_URL explicitly to PostgreSQL database {DEMO_DB}.")
    conn = await asyncpg.connect(dsn)
    try:
        if await conn.fetchval("SELECT current_database()") != DEMO_DB:
            raise RuntimeError("Refusing to write outside the demo database.")
        async with conn.transaction():
            await conn.execute("LOCK TABLE users, apps, visits, reviews IN ACCESS EXCLUSIVE MODE")
            populated = await conn.fetchval(
                "SELECT EXISTS(SELECT 1 FROM users UNION ALL SELECT 1 FROM apps "
                "UNION ALL SELECT 1 FROM visits UNION ALL SELECT 1 FROM reviews)"
            )
            if populated:
                raise RuntimeError("Demo tables already contain data. No changes were made.")
            await conn.executemany(
                "INSERT INTO users (tg_id, username, created_at, updated_at) VALUES ($1,$2,$3,$4)",
                data.users,
            )
            await conn.executemany(
                "INSERT INTO apps (type, title, category, created_at, updated_at) VALUES ($1::app_type,$2,$3,$4,$5)",
                data.apps,
            )
            users = {row["tg_id"]: row["id"] for row in await conn.fetch("SELECT id, tg_id FROM users")}
            apps = {row["title"]: row["id"] for row in await conn.fetch("SELECT id, title FROM apps")}
            await conn.executemany(
                "INSERT INTO visits (user_id, app_id, ts, day, source) VALUES ($1,$2,$3,$4,$5)",
                [(users[tg], apps[title], ts, day, source) for tg, title, ts, day, source in data.visits],
            )
            await conn.executemany(
                "INSERT INTO reviews (app_id, author_key, rating, text, created_at) VALUES ($1,$2,$3,$4,$5)",
                [(apps[title], key, rating, text, ts) for title, key, rating, text, ts in data.reviews],
            )
            await conn.execute(
                "UPDATE apps a SET rating = r.avg_rating "
                "FROM (SELECT app_id, AVG(rating) AS avg_rating FROM reviews GROUP BY app_id) r "
                "WHERE a.id = r.app_id"
            )
    finally:
        await conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--end-date", type=date.fromisoformat, default=date(2026, 12, 20))
    parser.add_argument("--days", type=int, default=90)
    parser.add_argument("--users", type=int, default=1200)
    parser.add_argument("--preview", action="store_true", help="Generate counts without writing to a database.")
    args = parser.parse_args()
    if args.end_date >= datetime.now(timezone.utc).date():
        parser.error("--end-date must precede today in UTC.")
    data = build_dataset(args.seed, args.end_date, args.days, args.users)
    print(f"SYNTHETIC | seed={args.seed} | days={args.days} | end_date={args.end_date}")
    print(f"users={len(data.users)} apps={len(data.apps)} visits={len(data.visits)} reviews={len(data.reviews)}")
    if not args.preview:
        asyncio.run(write_dataset(data))
        print(f"Inserted into {DEMO_DB}.")


if __name__ == "__main__":
    main()
