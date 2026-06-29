"""
database/db_manager.py — Async PostgreSQL layer for Focus & Burnout Micro-Journal.

All public functions acquire a connection from the module-level pool and release
it automatically via the async-with context manager.  No connection object ever
leaks into calling code.

Schema
──────
users
    user_id   BIGINT PK
    username  TEXT
    language  TEXT  DEFAULT 'en'
    timezone  INTEGER DEFAULT 0   (UTC offset in whole hours, e.g. +3 → 3)
    current_streak INTEGER DEFAULT 0
    last_active_date DATE
    push_morning INTEGER DEFAULT 9
    push_midday INTEGER DEFAULT 15
    push_evening INTEGER DEFAULT 21

daily_logs
    id               SERIAL PK
    user_id          BIGINT FK → users
    date             DATE
    morning_focus    TEXT
    energy_midday    INTEGER  (1 charged | 0 neutral | -1 draining)
    focus_done       INTEGER  (1 yes | 0 partial | -1 no)
    evening_insight  TEXT
    timestamp        TIMESTAMP DEFAULT NOW()

    UNIQUE (user_id, date)   ← one row per user per calendar day
"""
import logging
from datetime import date
from typing import Optional

import asyncpg
from config import DATABASE_URL

logger = logging.getLogger(__name__)

# Module-level connection pool — initialised once in main.py on startup.
_pool: Optional[asyncpg.Pool] = None


# ── Pool lifecycle ─────────────────────────────────────────────────────────────

async def init_db_pool() -> None:
    """Create the global asyncpg connection pool.

    statement_cache_size=0 is required when connecting through Supabase /
    PgBouncer in transaction-pooling mode (port 6543).  It is harmless on a
    direct PostgreSQL connection.

    SSL is enabled with a permissive context for cloud providers like Supabase.
    """
    import ssl
    ssl_ctx = ssl.create_default_context()
    ssl_ctx.check_hostname = False
    ssl_ctx.verify_mode = ssl.CERT_NONE

    global _pool
    _pool = await asyncpg.create_pool(
        DATABASE_URL,
        min_size=1,
        max_size=10,
        statement_cache_size=0,
        ssl=ssl_ctx,
    )
    logger.info("PostgreSQL connection pool established.")


async def close_db_pool() -> None:
    """Gracefully close the pool on bot shutdown."""
    if _pool:
        await _pool.close()
        logger.info("PostgreSQL connection pool closed.")


# ── Schema initialisation ──────────────────────────────────────────────────────

async def create_tables() -> None:
    """Idempotently create all tables and indexes.

    Safe to call on every startup — uses IF NOT EXISTS / ON CONFLICT guards.
    """
    async with _pool.acquire() as conn:
        await conn.execute("""
            -- ── users ──────────────────────────────────────────────────────
            CREATE TABLE IF NOT EXISTS users (
                user_id BIGINT PRIMARY KEY,
                username TEXT,
                language TEXT DEFAULT 'en',
                timezone INTEGER DEFAULT 0,
                current_streak INTEGER DEFAULT 0,
                last_active_date DATE,
                push_morning INTEGER DEFAULT 9,
                push_midday INTEGER DEFAULT 15,
                push_evening INTEGER DEFAULT 21
            );

            -- ── daily_logs ─────────────────────────────────────────────────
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

            -- ── focus_items ─────────────────────────────────────────────────
            CREATE TABLE IF NOT EXISTS focus_items (
                id           SERIAL    PRIMARY KEY,
                user_id      BIGINT    NOT NULL REFERENCES users(user_id),
                date         DATE      NOT NULL DEFAULT CURRENT_DATE,
                focus_text   TEXT      NOT NULL,
                category     TEXT      DEFAULT NULL,
                is_done      BOOLEAN   NOT NULL DEFAULT FALSE
            );

            CREATE INDEX IF NOT EXISTS idx_focus_items_date ON focus_items(date);
        """)

        # Add new columns if they don't exist (for migration)
        await conn.execute("""
            ALTER TABLE users ADD COLUMN IF NOT EXISTS current_streak INTEGER DEFAULT 0;
            ALTER TABLE users ADD COLUMN IF NOT EXISTS last_active_date DATE;
            ALTER TABLE users ADD COLUMN IF NOT EXISTS push_morning INTEGER DEFAULT 9;
            ALTER TABLE users ADD COLUMN IF NOT EXISTS push_midday INTEGER DEFAULT 15;
            ALTER TABLE users ADD COLUMN IF NOT EXISTS push_evening INTEGER DEFAULT 21;
            
            ALTER TABLE focus_items ADD COLUMN IF NOT EXISTS category TEXT DEFAULT NULL;
        """)

async def _update_streak(conn: asyncpg.Connection, user_id: int, log_date: date) -> None:
    """Helper to update the user's streak when they perform an activity."""
    user = await conn.fetchrow(
        "SELECT current_streak, last_active_date FROM users WHERE user_id = $1", user_id
    )
    if not user:
        return
        
    last_active = user["last_active_date"]
    current_streak = user["current_streak"] or 0
    
    if last_active == log_date:
        return  # Already active today, streak is unchanged
        
    from datetime import timedelta
    if last_active == log_date - timedelta(days=1):
        # Consecutive day
        new_streak = current_streak + 1
    else:
        # Missed a day or first time
        new_streak = 1
        
    await conn.execute(
        "UPDATE users SET current_streak = $1, last_active_date = $2 WHERE user_id = $3",
        new_streak, log_date, user_id
    )
    logger.info("Database schema verified / created.")


# ── User helpers ───────────────────────────────────────────────────────────────

async def upsert_user(user_id: int, username: Optional[str]) -> None:
    """Register a new user or refresh their username on /start."""
    async with _pool.acquire() as conn:
        await conn.execute(
            """
            INSERT INTO users (user_id, username)
            VALUES ($1, $2)
            ON CONFLICT (user_id) DO UPDATE
                SET username = EXCLUDED.username
            """,
            user_id,
            username or "",
        )


async def get_user(user_id: int) -> Optional[asyncpg.Record]:
    """Return the full users row or None if the user is not registered."""
    async with _pool.acquire() as conn:
        return await conn.fetchrow(
            "SELECT user_id, username, language, timezone FROM users WHERE user_id = $1",
            user_id,
        )


async def get_user_language(user_id: int) -> str:
    """Return the user's preferred UI language ('en' or 'ru')."""
    async with _pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT language FROM users WHERE user_id = $1", user_id
        )
        return row["language"] if row else "en"


async def set_user_language(user_id: int, language: str) -> None:
    """Persist a language preference ('en' | 'ru')."""
    async with _pool.acquire() as conn:
        await conn.execute(
            "UPDATE users SET language = $1 WHERE user_id = $2",
            language,
            user_id,
        )


async def set_user_timezone(user_id: int, tz_offset: int) -> None:
    """Persist a UTC offset integer (e.g. 3 for UTC+3, -5 for UTC-5).

    Valid range: -12 … +14  (clamped silently at the DB layer by the caller).
    """
    async with _pool.acquire() as conn:
        await conn.execute(
            "UPDATE users SET timezone = $1 WHERE user_id = $2",
            tz_offset,
            user_id,
        )


async def get_all_users() -> list[asyncpg.Record]:
    """Return all registered users and their settings.

    Called by the scheduler every hour to determine who should receive a push.
    """
    async with _pool.acquire() as conn:
        return await conn.fetch(
            "SELECT user_id, language, timezone, push_morning, push_midday, push_evening FROM users"
        )

async def update_user_push_time(user_id: int, time_type: str, hour: int) -> None:
    """Update a specific push notification time.
    time_type must be one of: 'push_morning', 'push_midday', 'push_evening'
    """
    if time_type not in ('push_morning', 'push_midday', 'push_evening'):
        return
        
    async with _pool.acquire() as conn:
        await conn.execute(
            f"UPDATE users SET {time_type} = $1 WHERE user_id = $2",
            hour,
            user_id,
        )

async def get_user_settings(user_id: int) -> dict:
    """Return user's current settings."""
    async with _pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT language, timezone, push_morning, push_midday, push_evening FROM users WHERE user_id = $1", user_id
        )
        return dict(row) if row else {
            "language": "en", "timezone": 0, "push_morning": 9, "push_midday": 15, "push_evening": 21
        }


# ── Daily-log UPSERT helpers ───────────────────────────────────────────────────
# Each function targets a single column so independent push windows never
# overwrite each other's data.

async def add_focus(user_id: int, log_date: date, focus_text: str, category: str = None) -> None:
    """Insert a new focus item for the given day."""
    async with _pool.acquire() as conn:
        await conn.execute(
            """
            INSERT INTO focus_items (user_id, date, focus_text, category)
            VALUES ($1, $2, $3, $4)
            """,
            user_id,
            log_date,
            focus_text,
            category
        )
        await _update_streak(conn, user_id, log_date)

async def get_today_focuses(user_id: int, log_date: date) -> list[asyncpg.Record]:
    """Get all focus items for a user on a specific date."""
    async with _pool.acquire() as conn:
        return await conn.fetch(
            """
            SELECT id, focus_text, is_done
            FROM focus_items
            WHERE user_id = $1 AND date = $2
            ORDER BY id ASC
            """,
            user_id,
            log_date,
        )

async def clear_today_focuses(user_id: int, log_date: date) -> None:
    """Delete all focus items for a user on a specific date."""
    async with _pool.acquire() as conn:
        await conn.execute(
            """
            DELETE FROM focus_items
            WHERE user_id = $1 AND date = $2
            """,
            user_id,
            log_date,
        )

async def toggle_focus_status(focus_id: int) -> bool:
    """Toggle the is_done status of a focus item. Returns the new status."""
    async with _pool.acquire() as conn:
        return await conn.fetchval(
            """
            UPDATE focus_items
            SET is_done = NOT is_done
            WHERE id = $1
            RETURNING is_done
            """,
            focus_id,
        )

async def get_focus_item(focus_id: int) -> asyncpg.Record | None:
    """Fetch a single focus item by ID."""
    async with _pool.acquire() as conn:
        return await conn.fetchrow(
            "SELECT id, focus_text, is_done, date, user_id FROM focus_items WHERE id = $1",
            focus_id,
        )

async def update_focus_text(focus_id: int, new_text: str) -> None:
    """Update the text of a single focus item."""
    async with _pool.acquire() as conn:
        await conn.execute(
            "UPDATE focus_items SET focus_text = $1 WHERE id = $2",
            new_text,
            focus_id,
        )

async def delete_focus_item(focus_id: int) -> None:
    """Delete a single focus item."""
    async with _pool.acquire() as conn:
        await conn.execute(
            "DELETE FROM focus_items WHERE id = $1",
            focus_id,
        )


async def upsert_energy_midday(user_id: int, log_date: date, value: int) -> None:
    """Create or update the energy_midday column for the given date."""
    async with _pool.acquire() as conn:
        await conn.execute(
            """
            INSERT INTO daily_logs (user_id, date, energy_midday)
            VALUES ($1, $2, $3)
            ON CONFLICT (user_id, date) DO UPDATE
                SET energy_midday = EXCLUDED.energy_midday
            """,
            user_id,
            log_date,
            value,
        )
        await _update_streak(conn, user_id, log_date)





async def upsert_evening_insight(
    user_id: int, log_date: date, insight: str
) -> None:
    """Create or update the evening_insight column for the given date."""
    async with _pool.acquire() as conn:
        await conn.execute(
            """
            INSERT INTO daily_logs (user_id, date, evening_insight)
            VALUES ($1, $2, $3)
            ON CONFLICT (user_id, date) DO UPDATE
                SET evening_insight = EXCLUDED.evening_insight
            """,
            user_id,
            log_date,
            insight,
        )
        await _update_streak(conn, user_id, log_date)


# ── Stats queries ──────────────────────────────────────────────────────────────

async def get_balance_stats(user_id: int) -> dict:
    """
    Compute stats needed by the 📊 My Balance panel without AI.
    Calculates completed vs total created focuses for Today, Current Week, and Current Month.
    """
    async with _pool.acquire() as conn:
        stats = await conn.fetchrow(
            """
            WITH focus_metrics AS (
                SELECT 
                    COUNT(*) FILTER (WHERE date = CURRENT_DATE) as today_total,
                    COUNT(*) FILTER (WHERE date = CURRENT_DATE AND is_done = TRUE) as today_completed,
                    COUNT(*) FILTER (WHERE date >= date_trunc('week', CURRENT_DATE)::date) as week_total,
                    COUNT(*) FILTER (WHERE date >= date_trunc('week', CURRENT_DATE)::date AND is_done = TRUE) as week_completed,
                    COUNT(*) FILTER (WHERE date >= date_trunc('month', CURRENT_DATE)::date) as month_total,
                    COUNT(*) FILTER (WHERE date >= date_trunc('month', CURRENT_DATE)::date AND is_done = TRUE) as month_completed
                FROM focus_items
                WHERE user_id = $1
            ),
            energy_metrics AS (
                SELECT 
                    array_agg(date ORDER BY date DESC) FILTER (WHERE energy_midday = -1) as low_energy_dates
                FROM daily_logs
                WHERE user_id = $1 AND date >= CURRENT_DATE - INTERVAL '30 days'
            )
            SELECT * FROM focus_metrics CROSS JOIN energy_metrics
            """,
            user_id,
        )

    # Fetch the pre-calculated streak from the users table
    async with _pool.acquire() as conn:
        user_row = await conn.fetchrow("SELECT current_streak FROM users WHERE user_id = $1", user_id)
    streak = user_row["current_streak"] if user_row else 0

    return {
        "today_total":      stats["today_total"] or 0,
        "today_completed":  stats["today_completed"] or 0,
        "week_total":       stats["week_total"] or 0,
        "week_completed":   stats["week_completed"] or 0,
        "month_total":      stats["month_total"] or 0,
        "month_completed":  stats["month_completed"] or 0,
        "streak":           streak,
        "low_energy_dates": stats["low_energy_dates"] or [],
    }


async def get_logs_for_period(user_id: int, days: int) -> list[dict]:
    """
    Return the daily_log rows + their focus items for AI analysis for the past X days.
    """
    import json
    async with _pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT
                dl.date,
                dl.energy_midday,
                dl.evening_insight,
                COALESCE(
                    json_agg(
                        json_build_object('text', fi.focus_text, 'is_done', fi.is_done, 'category', fi.category)
                    ) FILTER (WHERE fi.id IS NOT NULL),
                    '[]'
                )::text as focuses
            FROM daily_logs dl
            LEFT JOIN focus_items fi ON dl.user_id = fi.user_id AND dl.date = fi.date
            WHERE dl.user_id = $1
              AND dl.date >= CURRENT_DATE - ($2::int * INTERVAL '1 day')
            GROUP BY dl.date, dl.energy_midday, dl.evening_insight
            ORDER BY dl.date ASC
            """,
            user_id,
            days,
        )
        
        result = []
        for r in rows:
            result.append({
                "date": r["date"],
                "energy_midday": r["energy_midday"],
                "evening_insight": r["evening_insight"],
                "focuses": json.loads(r["focuses"]) if isinstance(r["focuses"], str) else r["focuses"]
            })
        return result

async def get_all_logs_for_export(user_id: int) -> list[asyncpg.Record]:
    """Fetch all daily logs and focuses for a user to export to CSV."""
    async with _pool.acquire() as conn:
        return await conn.fetch(
            """
            SELECT
                dl.date,
                dl.energy_midday,
                dl.evening_insight,
                COALESCE(
                    json_agg(
                        json_build_object('text', fi.focus_text, 'is_done', fi.is_done, 'category', fi.category)
                    ) FILTER (WHERE fi.id IS NOT NULL),
                    '[]'::json
                ) as focuses
            FROM daily_logs dl
            LEFT JOIN focus_items fi ON dl.user_id = fi.user_id AND dl.date = fi.date
            WHERE dl.user_id = $1
            GROUP BY dl.date, dl.energy_midday, dl.evening_insight
            ORDER BY dl.date DESC
            """,
            user_id,
        )

async def cleanup_old_records(days: int = 30) -> None:
    """
    Deletes all daily_logs and focus_items that are older than X days.
    Streak logic uses the `users` table directly, so history can be safely deleted.
    """
    async with _pool.acquire() as conn:
        # Delete focus items first to avoid any potential orphaned data
        await conn.execute(
            """
            DELETE FROM focus_items
            WHERE date < CURRENT_DATE - ($1::int * INTERVAL '1 day')
            """,
            days
        )
        # Delete daily logs
        await conn.execute(
            """
            DELETE FROM daily_logs
            WHERE date < CURRENT_DATE - ($1::int * INTERVAL '1 day')
            """,
            days
        )
        logger.info("Cleaned up DB records older than %d days.", days)
