"""
handlers/common.py — /start, main-menu dispatch, and ⚙️ Settings flow.

Handled events
──────────────
• /start command           → register user, show main menu
• ⚙️ Settings button       → settings inline menu
• settings_main callback   → back to settings root
• settings_language cb     → language picker
• settings_timezone cb     → timezone picker
• set_lang:<code> cb       → persist language, refresh keyboards
• set_tz:<offset> cb       → persist timezone offset
• Fallback text message    → "use the menu buttons" nudge
"""
import logging

from aiogram import F, Router
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from database.db_manager import (
    get_user,
    get_user_language,
    set_user_language,
    set_user_timezone,
    update_user_push_time,
    upsert_user,
    get_all_logs_for_export,
)
from keyboards.inline import (
    CB_SET_LANG,
    CB_SET_TZ,
    CB_SETTINGS_LANG,
    CB_SETTINGS_MAIN,
    CB_SETTINGS_TZ,
    CB_SETTINGS_PUSH_M,
    CB_SETTINGS_PUSH_D,
    CB_SETTINGS_PUSH_E,
    CB_SET_PUSH,
    CB_EXPORT_DATA,
    language_keyboard,
    settings_main_keyboard,
    push_time_keyboard,
    timezone_keyboard,
)
from keyboards.reply import main_menu_keyboard
from locales import LOCALES, get_text

logger = logging.getLogger(__name__)
router = Router(name="common")


# ── /start ─────────────────────────────────────────────────────────────────────

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    """Register the user and display the language picker."""
    user = message.from_user
    await upsert_user(user_id=user.id, username=user.username)
    await state.clear()  # cancel any in-progress FSM flow

    logger.info("User %s started the bot, asking for language.", user.id)

    await message.answer(
        text="👋 Welcome! Please select your language:\n\n👋 Добро пожаловать! Пожалуйста, выберите язык:",
        reply_markup=language_keyboard(current_lang="", is_onboarding=True),
    )


# ── ⚙️ Settings button ─────────────────────────────────────────────────────────

@router.message(
    F.text.in_([LOCALES["btn_settings"]["en"], LOCALES["btn_settings"]["ru"]])
)
async def cmd_settings(message: Message) -> None:
    """Settings menu."""
    lang = await get_user_language(message.from_user.id)
    await message.answer(
        text=get_text("settings_main", lang),
        reply_markup=settings_main_keyboard(lang),
    )


# ── Settings callbacks ─────────────────────────────────────────────────────────

@router.callback_query(F.data == CB_SETTINGS_MAIN)
async def cb_settings_main(callback: CallbackQuery) -> None:
    """Return to the settings root screen."""
    lang = await get_user_language(callback.from_user.id)
    await callback.message.edit_text(
        text=get_text("settings_main", lang),
        reply_markup=settings_main_keyboard(lang),
    )
    await callback.answer()

@router.callback_query(F.data == CB_SETTINGS_PUSH_M)
async def cb_settings_push_m(callback: CallbackQuery) -> None:
    lang = await get_user_language(callback.from_user.id)
    await callback.message.edit_text(
        get_text("settings_push_morning", lang), reply_markup=push_time_keyboard("push_morning", lang)
    )

@router.callback_query(F.data == CB_SETTINGS_PUSH_D)
async def cb_settings_push_d(callback: CallbackQuery) -> None:
    lang = await get_user_language(callback.from_user.id)
    await callback.message.edit_text(
        get_text("settings_push_midday", lang), reply_markup=push_time_keyboard("push_midday", lang)
    )

@router.callback_query(F.data == CB_SETTINGS_PUSH_E)
async def cb_settings_push_e(callback: CallbackQuery) -> None:
    lang = await get_user_language(callback.from_user.id)
    await callback.message.edit_text(
        get_text("settings_push_evening", lang), reply_markup=push_time_keyboard("push_evening", lang)
    )

@router.callback_query(F.data.startswith(f"{CB_SET_PUSH}:"))
async def cb_set_push_time(callback: CallbackQuery) -> None:
    """Handle setting a push notification time."""
    _, time_type, hour_str = callback.data.split(":")
    hour = int(hour_str)
    user_id = callback.from_user.id
    lang = await get_user_language(user_id)
    
    await update_user_push_time(user_id, time_type, hour)
    
    await callback.answer(f"✅ {hour:02d}:00")
    await cb_settings_main(callback)

@router.callback_query(F.data == CB_EXPORT_DATA)
async def cb_export_data(callback: CallbackQuery) -> None:
    """Generate and send CSV export."""
    import csv
    import io
    import json
    from aiogram.types import BufferedInputFile
    
    user_id = callback.from_user.id
    lang = await get_user_language(user_id)
    logs = await get_all_logs_for_export(user_id)
    
    if not logs:
        await callback.answer("No data found.", show_alert=True)
        return
        
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Date", "Energy Level (-1=Low, 0=Neutral, 1=High)", "Evening Insight", "Focuses"])
    
    for row in logs:
        # Format focuses nicely
        focus_list = json.loads(row["focuses"]) if isinstance(row["focuses"], str) else row["focuses"]
        focus_str = "; ".join([f"[{'x' if f['is_done'] else ' '}] {f['text']}" for f in focus_list])
        
        writer.writerow([
            row["date"],
            row["energy_midday"] if row["energy_midday"] is not None else "",
            row["evening_insight"] or "",
            focus_str
        ])
        
    csv_bytes = output.getvalue().encode('utf-8')
    file = BufferedInputFile(csv_bytes, filename=f"journal_export_{user_id}.csv")
    
    await callback.message.answer_document(
        document=file,
        caption=get_text("settings_export_done", lang)
    )
    await callback.answer()

@router.callback_query(F.data == CB_SETTINGS_LANG)
async def cb_settings_language(callback: CallbackQuery) -> None:
    """Show the language picker."""
    lang = await get_user_language(callback.from_user.id)
    await callback.message.edit_text(
        text=get_text("language_title", lang),
        reply_markup=language_keyboard(current_lang=lang),
    )
    await callback.answer()


@router.callback_query(F.data.startswith(f"{CB_SET_LANG}:"))
async def cb_set_language(callback: CallbackQuery) -> None:
    """Persist language choice and refresh both inline and reply keyboards."""
    parts = callback.data.split(":")
    new_lang = parts[1]
    if new_lang not in ("en", "ru"):
        await callback.answer("Invalid language.", show_alert=True)
        return

    user_id = callback.from_user.id
    await set_user_language(user_id, new_lang)

    is_onboarding = len(parts) > 2 and parts[2] == "start"

    if is_onboarding:
        await callback.message.delete()
        user = callback.from_user
        await callback.message.answer(
            text=get_text("start_greeting", new_lang, name=user.first_name or "friend"),
            reply_markup=main_menu_keyboard(new_lang),
        )
        await callback.answer()
        return

    # Update the inline picker (checkmark moves to the new choice)
    await callback.message.edit_text(
        text=get_text("language_title", new_lang),
        reply_markup=language_keyboard(current_lang=new_lang),
    )
    # Refresh the reply keyboard with the new language
    await callback.message.answer(
        text=get_text("language_updated", new_lang),
        reply_markup=main_menu_keyboard(new_lang),
    )
    await callback.answer()


@router.callback_query(F.data == CB_SETTINGS_TZ)
async def cb_settings_timezone(callback: CallbackQuery) -> None:
    """Show the timezone picker grid."""
    user_id = callback.from_user.id
    user = await get_user(user_id)
    lang = user["language"] if user else "en"
    current_tz = user["timezone"] if user else 0

    await callback.message.edit_text(
        text=get_text("timezone_title", lang, current=current_tz),
        reply_markup=timezone_keyboard(current_tz=current_tz, lang=lang),
    )
    await callback.answer()


@router.callback_query(F.data.startswith(f"{CB_SET_TZ}:"))
async def cb_set_timezone(callback: CallbackQuery) -> None:
    """Persist the selected UTC offset and confirm."""
    try:
        offset = int(callback.data.split(":")[1])
        if not (-12 <= offset <= 14):
            raise ValueError("Out of range")
    except (IndexError, ValueError):
        await callback.answer("Invalid offset.", show_alert=True)
        return

    user_id = callback.from_user.id
    await set_user_timezone(user_id, offset)

    lang = await get_user_language(user_id)

    # Refresh the grid with the new checkmark
    await callback.message.edit_text(
        text=get_text("timezone_title", lang, current=offset),
        reply_markup=timezone_keyboard(current_tz=offset, lang=lang),
    )
    await callback.answer(
        get_text("timezone_updated", lang, offset=offset),
        show_alert=False,
    )


# ── Fallback text handler (must be LAST in this router) ───────────────────────

@router.message(F.text)
async def handle_unknown(message: Message) -> None:
    """Catch any text that wasn't matched by a more specific handler."""
    lang = await get_user_language(message.from_user.id)
    await message.answer(
        text=get_text("unknown_command", lang),
        reply_markup=main_menu_keyboard(lang),
    )
