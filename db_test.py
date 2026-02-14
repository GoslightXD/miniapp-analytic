import asyncio, asyncpg

async def main():
    conn = await asyncpg.connect(
        host="127.0.0.1",
        port=5432,
        user="miniapp",
        password="miniapp",
        database="miniapp",
        ssl=False,
    )
    await conn.close()
    print("DB OK")

asyncio.run(main())
