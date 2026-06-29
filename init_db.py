"""
init_db.py — One-shot script to create tables in the PostgreSQL database.

Reads DATABASE_URL from .env and connects via asyncpg with SSL.
Safe to run multiple times (all CREATE statements use IF NOT EXISTS).
"""
import asyncio
import os
import ssl
import sys

import asyncpg
from dotenv import load_dotenv

# Load .env from the same directory as this script
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))


async def main() -> None:
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        print("[ERROR] DATABASE_URL not found in .env file.")
        sys.exit(1)

    print(f"Connecting to database...")

    # Create a permissive SSL context for Supabase pooler
    ssl_ctx = ssl.create_default_context()
    ssl_ctx.check_hostname = False
    ssl_ctx.verify_mode = ssl.CERT_NONE

    try:
        conn = await asyncpg.connect(db_url, ssl=ssl_ctx, statement_cache_size=0)
    except Exception as e:
        print(f"[ERROR] Connection failed: {e}")
        print("\nPlease check that your DATABASE_URL in .env is correct.")
        sys.exit(1)

    print("Connected! Creating tables...")

    try:
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id   BIGINT  PRIMARY KEY,
                username  TEXT,
                language  TEXT    NOT NULL DEFAULT 'en',
                timezone  INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS daily_logs (
                id               SERIAL    PRIMARY KEY,
                user_id          BIGINT    NOT NULL REFERENCES users(user_id),
                date             DATE      NOT NULL,
                energy_midday    INTEGER   CHECK(energy_midday   IN (-1, 0, 1)),
                evening_insight  TEXT,
                timestamp        TIMESTAMP NOT NULL DEFAULT NOW(),
                CONSTRAINT uq_user_date UNIQUE (user_id, date)
            );
            
            ALTER TABLE daily_logs DROP COLUMN IF EXISTS morning_focus;
            ALTER TABLE daily_logs DROP COLUMN IF EXISTS focus_done;

            CREATE INDEX IF NOT EXISTS idx_daily_logs_user_date
                ON daily_logs (user_id, date DESC);

            CREATE TABLE IF NOT EXISTS focus_items (
                id           SERIAL    PRIMARY KEY,
                user_id      BIGINT    NOT NULL REFERENCES users(user_id),
                date         DATE      NOT NULL DEFAULT CURRENT_DATE,
                focus_text   TEXT      NOT NULL,
                is_done      BOOLEAN   NOT NULL DEFAULT FALSE
            );

            CREATE INDEX IF NOT EXISTS idx_focus_items_user_date
                ON focus_items (user_id, date DESC);
        """)
        print("Tables created successfully!")
    except Exception as e:
        print(f"[ERROR] Failed to create tables: {e}")
        sys.exit(1)
    finally:
        await conn.close()

    print("\nDatabase setup complete! You can now run: python main.py")


if __name__ == "__main__":
    asyncio.run(main())
