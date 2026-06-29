"""
main.py — Entry point for Focus & Burnout Micro-Journal bot.

Modes
─────
LOCAL  (default) — pure long-polling, no HTTP server needed.
RENDER            — set env var RENDER=true to also start a health-check
                    HTTP server on $PORT (required by Render Web Service tier).

Startup sequence
────────────────
1. Initialise PostgreSQL connection pool.
2. Run CREATE TABLE IF NOT EXISTS for all tables.
3. Build Bot + Dispatcher (MemoryStorage for FSM).
4. Register all routers in the correct priority order.
5. Initialise and start APScheduler.
6. [RENDER only] Start the health-check HTTP server.
7. Begin long-polling.

Shutdown sequence
─────────────────
On Ctrl-C / SIGTERM — APScheduler, HTTP server (if any), asyncpg pool,
and Bot aiohttp session are all closed gracefully.
"""
import asyncio
import logging
import os
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

import config
from database.db_manager import close_db_pool, create_tables, init_db_pool
from handlers import common, morning, midday, evening, balance, analysis
from scheduler.scheduler import create_scheduler


# ── Logging ────────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    stream=sys.stdout,
)
logger = logging.getLogger(__name__)

# True when running on Render (or any host that sets RENDER=true)
_ON_RENDER: bool = os.environ.get("RENDER", "").lower() in ("1", "true", "yes")


# ── Optional Render health-check server ───────────────────────────────────────

async def _start_health_server():
    """
    Start a minimal HTTP server on $PORT so Render's health-check passes.
    Only called when RENDER=true is present in the environment.
    Returns the AppRunner so it can be cleaned up on shutdown.
    """
    from aiohttp import web

    app = web.Application()
    app.router.add_get("/", lambda _: web.Response(text="OK"))
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 8080))
    await web.TCPSite(runner, "0.0.0.0", port).start()
    logger.info("Health-check server started on port %d.", port)
    return runner


# ── Main ───────────────────────────────────────────────────────────────────────

async def main() -> None:
    """Assemble and run the bot."""

    # ── Database ───────────────────────────────────────────────────────────────
    logger.info("Connecting to PostgreSQL…")
    await init_db_pool()
    await create_tables()
    logger.info("Database ready.")

    # ── Bot + Dispatcher ───────────────────────────────────────────────────────
    bot = Bot(
        token=config.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )

    storage = MemoryStorage()
    dp      = Dispatcher(storage=storage)

    # ── Routers (ORDER MATTERS in aiogram 3.x) ─────────────────────────────────
    # FSM-bearing routers must come before the catch-all common router.
    dp.include_router(morning.router)    # FSM: WaitingForFocus
    dp.include_router(evening.router)    # FSM: WaitingForInsight + Step A cb
    dp.include_router(midday.router)     # inline callback only
    dp.include_router(balance.router)    # button, no FSM
    dp.include_router(analysis.router)   # button, no FSM
    dp.include_router(common.router)     # /start, settings, fallback — LAST

    # ── APScheduler ────────────────────────────────────────────────────────────
    scheduler = create_scheduler(bot=bot, storage=storage)
    scheduler.start()
    logger.info("APScheduler started.")

    # ── Health-check server (Render only) ──────────────────────────────────────
    runner = None
    if _ON_RENDER:
        runner = await _start_health_server()
    else:
        logger.info("Running locally — health-check server disabled.")

    # Drop stale updates that accumulated while the bot was offline
    await bot.delete_webhook(drop_pending_updates=True)
    logger.info("Bot is running. Press Ctrl-C to stop.")

    try:
        await dp.start_polling(
            bot,
            allowed_updates=dp.resolve_used_update_types(),
        )
    finally:
        logger.info("Shutting down…")
        scheduler.shutdown(wait=False)
        if runner:
            await runner.cleanup()
        await bot.session.close()
        await close_db_pool()
        logger.info("Shutdown complete.")


if __name__ == "__main__":
    asyncio.run(main())

