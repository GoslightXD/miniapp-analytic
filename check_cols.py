import asyncio
import asyncpg

async def main():
    conn = await asyncpg.connect("postgresql://miniapp:miniapp@127.0.0.1:5432/miniapp", ssl=False)
    rows = await conn.fetch("""
        SELECT column_name
        FROM information_schema.columns
        WHERE table_name='apps'
        ORDER BY column_name
    """)
    print([r["column_name"] for r in rows])
    await conn.close()

asyncio.run(main())
