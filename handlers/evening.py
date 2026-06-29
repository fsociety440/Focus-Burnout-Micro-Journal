"""
handlers/evening.py — Evening close-of-day flow (two steps).

Step A — Inline button (did you complete your focus?)
    Callback: evening_done:1 / :0 / :-1
    → persists focus_done
    → sends Step B prompt + Skip button
    → enters FSM DailyFlow.waiting_for_insight

Step B — Text input OR "Skip" button
    Text: optionally AI-compressed if >150 chars → persists evening_insight
    Skip callback: evening_insight left as NULL

Guard: if no morning_focus exists for today, the APScheduler push (or
evening_done callback) shows a warning and exits gracefully.
"""
import logging
from datetime import date

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from database.db_manager import (
    get_user_language,
    upsert_evening_insight,
)
from keyboards.inline import CB_EVENING_SKIP, evening_skip_keyboard
from keyboards.reply import main_menu_keyboard
from locales import get_text
from services.openrouter import compress_insight
from states.states import DailyFlow

logger = logging.getLogger(__name__)
router = Router(name="evening")

_INSIGHT_COMPRESS_THRESHOLD = 150  # chars


# ── Step B: insight text input ────────────────────────────────────────────────

@router.message(DailyFlow.waiting_for_insight, F.text)
async def handle_insight_input(message: Message, state: FSMContext) -> None:
    """
    Receive the evening insight text.

    If the text exceeds 150 characters, send it to the AI for compression
    before saving.  Shows a temporary "compressing…" message that is deleted
    after the AI call completes.
    """
    user_id  = message.from_user.id
    raw_text = message.text.strip()
    lang     = await get_user_language(user_id)
    today    = date.today()

    insight: str
    if len(raw_text) > _INSIGHT_COMPRESS_THRESHOLD:
        # Notify the user that compression is happening
        thinking_msg = await message.answer(get_text("evening_compressing", lang))
        insight = await compress_insight(raw_text, lang)
        await thinking_msg.delete()
    else:
        insight = raw_text

    await upsert_evening_insight(user_id, today, insight)
    await state.clear()

    logger.info(
        "User %s saved evening insight for %s (compressed=%s).",
        user_id, today, len(raw_text) > _INSIGHT_COMPRESS_THRESHOLD,
    )

    await message.answer(
        text=get_text("evening_saved_with_insight", lang, insight=insight),
        reply_markup=main_menu_keyboard(lang),
    )


# ── Step B: "Skip" button ─────────────────────────────────────────────────────

@router.callback_query(F.data == CB_EVENING_SKIP)
async def handle_evening_skip(callback: CallbackQuery, state: FSMContext) -> None:
    """
    User skipped the insight step.  Leave evening_insight as NULL in the DB.
    """
    user_id = callback.from_user.id
    lang    = await get_user_language(user_id)

    await state.clear()
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer(
        text=get_text("evening_saved", lang),
        reply_markup=main_menu_keyboard(lang),
    )
    await callback.answer()
