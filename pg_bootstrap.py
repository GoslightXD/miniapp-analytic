import asyncio
import asyncpg

POSTGRES_PASSWORD = "postgres"  # <-- свой пароль

async def main():
    conn = await asyncpg.connect(
        host="127.0.0.1",
        port=5432,
        user="postgres",
        password=POSTGRES_PASSWORD,
        database="postgres",
        ssl=False,
    )

    # создать пользователя (если нет)
    await conn.execute("""
    DO $$
    BEGIN
        IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'miniapp') THEN
            CREATE ROLE miniapp LOGIN PASSWORD 'miniapp';
        END IF;
    END$$;
    """)

    # создать базу (если нет)
    exists = await conn.fetchval("SELECT 1 FROM pg_database WHERE datname='miniapp'")
    if not exists:
        await conn.execute("CREATE DATABASE miniapp OWNER miniapp")

    await conn.close()
    print("BOOTSTRAP OK")

asyncio.run(main())
