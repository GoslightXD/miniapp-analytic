import asyncio
import asyncpg

async def main():
    conn = await asyncpg.connect(
        host="127.0.0.1",
        port=5432,
        user="postgres",
        password="postgres",   # <-- поставь пароль, который задавал при установке
        database="postgres",
        ssl=False,
    )
    v = await conn.fetchval("select version()")
    print(v)
    await conn.close()

asyncio.run(main())
