"""
handlers/midday.py — Midday energy check-in inline callback.

Triggered by:
    • APScheduler midday push (sends the message with midday_keyboard)
    • The inline buttons on that message: midday_energy:1 / :0 / :-1

Guard: if the user has no morning_focus for today, the callback shows a
friendly warning instead of saving an orphaned midday entry.
"""
import logging
from datetime import date

from aiogram import F, Router
from aiogram.types import CallbackQuery

from database.db_manager import (
    get_user_language,
    upsert_energy_midday,
    toggle_focus_status,
    get_today_focuses,
)
from keyboards.inline import CB_MIDDAY_ENERGY, CB_TOGGLE_FOCUS, midday_focus_keyboard
from locales import get_text

logger = logging.getLogger(__name__)
router = Router(name="midday")


@router.callback_query(F.data.startswith(f"{CB_MIDDAY_ENERGY}:"))
async def handle_midday_energy(callback: CallbackQuery) -> None:
    """
    Parse the energy value from the callback data and persist it.

    Callback data format: midday_energy:<value>
    where <value> ∈ {"1", "0", "-1"}.
    """
    user_id = callback.from_user.id
    lang    = await get_user_language(user_id)
    today   = date.today()

    # ── Parse energy value ─────────────────────────────────────────────────────
    try:
        value = int(callback.data.split(":")[1])
        if value not in (-1, 0, 1):
            raise ValueError("value out of range")
    except (IndexError, ValueError):
        logger.error("Malformed midday callback data: %s", callback.data)
        await callback.answer("⚠️ Invalid option.", show_alert=True)
        return

    # ── Guard: require a focus for today ───────────────────────────────
    focuses = await get_today_focuses(user_id, today)

    if not focuses:
        await callback.answer(
            get_text("midday_no_focus", lang), show_alert=True
        )
        return

    # ── Persist ────────────────────────────────────────────────────────────────
    await upsert_energy_midday(user_id, today, value)
    logger.info("User %s midday energy=%s for %s.", user_id, value, today)

    # Remove the inline keyboard so the button can't be pressed twice
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer(get_text("midday_saved", lang))
    await callback.answer()

@router.callback_query(F.data.startswith(f"{CB_TOGGLE_FOCUS}:"))
async def handle_toggle_focus(callback: CallbackQuery) -> None:
    """Toggle the is_done status of a focus item."""
    user_id = callback.from_user.id
    lang = await get_user_language(user_id)
    today = date.today()
    
    try:
        focus_id = int(callback.data.split(":")[1])
    except (IndexError, ValueError):
        await callback.answer("⚠️ Invalid focus item.", show_alert=True)
        return
        
    await toggle_focus_status(focus_id)
    
    # Rebuild keyboard with updated status
    focuses = await get_today_focuses(user_id, today)
    await callback.message.edit_reply_markup(
        reply_markup=midday_focus_keyboard(focuses, lang)
    )
    await callback.answer()
