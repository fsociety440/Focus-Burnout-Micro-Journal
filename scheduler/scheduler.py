"""
scheduler/scheduler.py — APScheduler-based push notification engine.

Architecture
────────────
One AsyncIOScheduler instance runs three recurring jobs, each firing
every hour on the minute (cron: minute=0).

Each job receives the Bot instance and the FSM storage and:
  1. Fetches all users from PostgreSQL with their timezone offset.
  2. Filters to only users whose LOCAL time matches the target hour.
     Local hour = (UTC_hour + tz_offset) % 24
  3. Sends the appropriate push message to each matching user.
  4. Wraps every individual send in try/except to catch:
       - TelegramForbiddenError  (user blocked the bot)
       - TelegramBadRequest      (chat not found, etc.)
       - Any other exception     (network blip, etc.)
     A single failure NEVER stops the batch for other users.

Morning push specifics
──────────────────────
After sending the morning focus prompt, the scheduler programmatically
sets the user's FSM state to DailyFlow.waiting_for_focus using the
dispatcher's storage and a StorageKey.  This means the user can reply
directly to the push message without pressing any button first.
"""
import logging
from datetime import datetime, timezone, timedelta

from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.base import BaseStorage, StorageKey
from apscheduler.schedulers.asyncio import AsyncIOScheduler

import config
from database.db_manager import (
    get_all_users,
    get_user_language,
    get_today_focuses,
    cleanup_old_records,
    get_logs_for_period,
)
from handlers.analysis import format_logs_for_ai
from keyboards.inline import midday_focus_keyboard, evening_skip_keyboard
from locales import get_text
from services.openrouter import get_burnout_analysis
from states.states import DailyFlow

logger = logging.getLogger(__name__)


# ── Internal send helper ───────────────────────────────────────────────────────

async def _safe_send(bot: Bot, user_id: int, **kwargs) -> bool:
    """
    Send a message to a single user, catching all Telegram errors.

    Returns True on success, False on any failure.
    Silently removes blocked users from consideration (TelegramForbiddenError).
    """
    try:
        await bot.send_message(chat_id=user_id, **kwargs)
        return True
    except TelegramForbiddenError:
        # User has blocked the bot — log once and move on.
        logger.warning("User %s has blocked the bot; skipping push.", user_id)
    except TelegramBadRequest as exc:
        logger.warning("Bad request for user %s: %s", user_id, exc)
    except Exception:
        logger.exception("Unexpected error sending to user %s", user_id)
    return False


# ── UTC hour helper ────────────────────────────────────────────────────────────

def _current_utc_hour() -> int:
    """Return the current UTC hour (0–23)."""
    return datetime.now(tz=timezone.utc).hour


# ── Push jobs ──────────────────────────────────────────────────────────────────

async def send_morning_push(bot: Bot, storage: BaseStorage) -> None:
    """
    09:00 local — send the morning focus prompt.

    After the push the user's FSM state is set to DailyFlow.waiting_for_focus
    so they can reply directly without pressing any button.
    """
    utc_hour = _current_utc_hour()
    users    = await get_all_users()

    logger.info("Morning push job: UTC hour=%d, checking %d users.", utc_hour, len(users))

    for user in users:
        user_id  : int = user["user_id"]
        tz_offset: int = user["timezone"]
        target   : int = user.get("push_morning", 9)
        lang     : str = user["language"]

        local_hour = (utc_hour + tz_offset) % 24
        if local_hour != target:
            continue

        lang = await get_user_language(user_id)
        sent = await _safe_send(
            bot,
            user_id,
            text=get_text("morning_prompt", lang),
            parse_mode="HTML",
        )

        if sent:
            # Programmatically put the user into the focus-waiting FSM state
            # so their next text message is captured as morning_focus.
            key = StorageKey(
                bot_id=bot.id,
                chat_id=user_id,
                user_id=user_id,
            )
            fsm = FSMContext(storage=storage, key=key)
            await fsm.set_state(DailyFlow.waiting_for_focus)
            logger.info("Morning push sent + FSM state set for user %s.", user_id)


async def send_midday_push(bot: Bot) -> None:
    """
    15:00 local — send the midday energy check-in with inline buttons.
    """
    utc_hour = _current_utc_hour()
    users    = await get_all_users()

    logger.info("Midday push job: UTC hour=%d, checking %d users.", utc_hour, len(users))

    for user in users:
        user_id  : int = user["user_id"]
        tz_offset: int = user["timezone"]
        target   : int = user.get("push_midday", 15)

        local_hour = (utc_hour + tz_offset) % 24
        if local_hour != target:
            continue

        lang = await get_user_language(user_id)
        focuses = await get_today_focuses(user_id, datetime.now(tz=timezone.utc).date())
        
        await _safe_send(
            bot,
            user_id,
            text=get_text("midday_prompt", lang),
            parse_mode="HTML",
            reply_markup=midday_focus_keyboard(focuses, lang),
        )
        logger.info("Midday push sent to user %s.", user_id)


async def send_evening_push(bot: Bot, storage: BaseStorage) -> None:
    """
    21:00 local — send the evening close-of-day prompt (Step B).
    """
    utc_hour = _current_utc_hour()
    users    = await get_all_users()

    logger.info("Evening push job: UTC hour=%d, checking %d users.", utc_hour, len(users))

    for user in users:
        user_id  : int = user["user_id"]
        tz_offset: int = user["timezone"]
        target   : int = user.get("push_evening", 21)

        local_hour = (utc_hour + tz_offset) % 24
        if local_hour != target:
            continue

        lang = await get_user_language(user_id)

        # Send intro message first, then the Step B prompt
        await _safe_send(
            bot, user_id,
            text=get_text("evening_intro", lang),
            parse_mode="HTML",
        )
        sent = await _safe_send(
            bot, user_id,
            text=get_text("evening_step_b_prompt", lang),
            parse_mode="HTML",
            reply_markup=evening_skip_keyboard(lang),
        )
        if sent:
            key = StorageKey(
                bot_id=bot.id,
                chat_id=user_id,
                user_id=user_id,
            )
            fsm = FSMContext(storage=storage, key=key)
            await fsm.set_state(DailyFlow.waiting_for_insight)
            logger.info("Evening push sent + FSM state set for user %s.", user_id)


# ── Weekly Digest job ──────────────────────────────────────────────────────────

async def send_weekly_digest(bot: Bot) -> None:
    """
    Weekly AI-powered digest/report.
    Fires every hour. Filters to users whose LOCAL time is Sunday at 20:00 (8 PM).
    Fetches the last 7 days of logs, sends them to OpenRouter for a burnout analysis,
    and sends the HTML-formatted report to the user.
    """
    utc_now = datetime.now(tz=timezone.utc)
    users = await get_all_users()

    logger.info("Weekly digest job: UTC time=%s, checking %d users.", utc_now, len(users))

    for user in users:
        user_id: int = user["user_id"]
        tz_offset: int = user["timezone"]
        lang: str = user["language"]

        # Calculate local time
        local_time = utc_now + timedelta(hours=tz_offset)

        # Check if Sunday (6) and 20:00 (8 PM)
        if local_time.weekday() != 6 or local_time.hour != 20:
            continue

        logger.info("Sending weekly digest to user %s (local time: %s)", user_id, local_time)

        # Fetch last 7 days logs
        logs = await get_logs_for_period(user_id, 7)
        if not logs:
            logger.info("Skipping weekly digest for user %s: no logs found.", user_id)
            continue

        logs_text = format_logs_for_ai(logs)
        title_text = get_text("weekly_digest_title", lang)

        try:
            ai_response = await get_burnout_analysis(logs_text, lang, "week")
            if not ai_response or "⚠️" in ai_response:
                logger.error("Failed to generate AI weekly response for user %s", user_id)
                continue

            full_text = f"📬 <b>{title_text}</b>\n\n{ai_response}"
            await _safe_send(bot, user_id, text=full_text, parse_mode="HTML")
            logger.info("Successfully sent weekly digest to user %s", user_id)
        except Exception:
            logger.exception("Failed to run weekly digest for user %s", user_id)


# ── Cleanup job ─────────────────────────────────────────────────────────────────

async def run_db_cleanup() -> None:
    """
    Runs once a day to clean up database records older than 30 days.
    """
    logger.info("Running daily database cleanup job.")
    try:
        await cleanup_old_records(30)
    except Exception:
        logger.exception("Failed to run daily database cleanup")

# ── Scheduler factory ──────────────────────────────────────────────────────────

def create_scheduler(bot: Bot, storage: BaseStorage) -> AsyncIOScheduler:
    """
    Build and return a configured AsyncIOScheduler.

    Three jobs are registered — one per push window — all running every hour
    on the hour.  Each job queries PostgreSQL at runtime and filters by the
    user's timezone offset, so no per-user cron entries are needed.

    Call scheduler.start() in main.py after the bot is initialised.
    """
    scheduler = AsyncIOScheduler(timezone="UTC")

    # Morning: fires every hour, checks internally if it's 09:00 local
    scheduler.add_job(
        send_morning_push,
        trigger="cron",
        minute=0,           # top of every hour
        kwargs={"bot": bot, "storage": storage},
        id="morning_push",
        replace_existing=True,
        max_instances=1,
    )

    # Midday
    scheduler.add_job(
        send_midday_push,
        trigger="cron",
        minute=0,
        kwargs={"bot": bot},
        id="midday_push",
        replace_existing=True,
        max_instances=1,
    )

    # Evening
    scheduler.add_job(
        send_evening_push,
        trigger="cron",
        minute=0,
        kwargs={"bot": bot, "storage": storage},
        id="evening_push",
        replace_existing=True,
        max_instances=1,
    )

    # Weekly AI digest: fires every hour, checks internally if Sunday 20:00 local time
    scheduler.add_job(
        send_weekly_digest,
        trigger="cron",
        minute=0,
        kwargs={"bot": bot},
        id="weekly_digest",
        replace_existing=True,
        max_instances=1,
    )

    # DB Cleanup: fires once a day at 00:00 UTC
    scheduler.add_job(
        run_db_cleanup,
        trigger="cron",
        hour=0,
        minute=0,
        id="db_cleanup_job",
        replace_existing=True,
        max_instances=1,
    )

    logger.info("APScheduler configured with 4 hourly push/digest jobs + 1 cleanup job.")
    return scheduler
