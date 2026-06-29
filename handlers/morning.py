"""
handlers/morning.py — "➕ Daily Focus (Morning)" button + FSM waiting_for_focus.

Flow
────
1. User taps the button  OR  APScheduler fires the morning push
   → bot sends the focus prompt and enters DailyFlow.waiting_for_focus.

2. User types their single daily objective
   → saved to daily_logs.morning_focus via UPSERT
   → state cleared, confirmation shown.

Guard: if the user already set a focus today, the prompt is replaced with a
friendly "already set" message and the state is NOT re-entered.
"""
import logging
from datetime import date

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

from database.db_manager import (
    get_user_language,
    get_today_focuses,
    add_focus,
    clear_today_focuses,
    get_focus_item,
    update_focus_text,
    delete_focus_item,
    toggle_focus_status,
)
from keyboards.reply import main_menu_keyboard
from keyboards.inline import (
    more_focus_keyboard, CB_ADD_ANOTHER, CB_CLOSE_MENU, CB_CLEAR_ALL,
    CB_MANAGE_FOCUSES, CB_FOCUS_ACTION, CB_EDIT_FOCUS, CB_DELETE_FOCUS, CB_TOGGLE_DONE,
    manage_focuses_keyboard, focus_action_keyboard, edit_focus_cancel_keyboard,
    focus_category_keyboard, CB_CAT_WORK, CB_CAT_HEALTH, CB_CAT_PERSONAL, CB_CAT_CHORES, CB_CAT_HABIT
)
from locales import LOCALES, get_text
from states.states import DailyFlow

logger = logging.getLogger(__name__)
router = Router(name="morning")


# ── Button trigger ─────────────────────────────────────────────────────────────

@router.message(
    F.text.in_([LOCALES["btn_morning"]["en"], LOCALES["btn_morning"]["ru"]])
)
async def handle_morning_button(message: Message, state: FSMContext) -> None:
    """
    Entry point from the main-menu button.

    Checks if a focus already exists for today to avoid duplicate entries.
    """
    user_id = message.from_user.id
    lang = await get_user_language(user_id)
    today = date.today()

    await state.clear()

    # Check for existing focuses today
    focuses = await get_today_focuses(user_id, today)

    if focuses:
        focus_list = "\n".join(
            f"✅ {f['focus_text']}" if f["is_done"] else f"❌ {f['focus_text']}"
            for f in focuses
        )
        # Already set — let them add another or close
        await message.answer(
            get_text("morning_already_set", lang, focus_list=focus_list),
            reply_markup=more_focus_keyboard(lang)
        )
        return

    await state.set_state(DailyFlow.waiting_for_focus)
    await message.answer(get_text("morning_prompt", lang))

# ── Callbacks for multiple focuses ──────────────────────────────────────────────

@router.callback_query(F.data == CB_ADD_ANOTHER)
async def cb_add_another(callback: CallbackQuery, state: FSMContext) -> None:
    """User wants to add another focus."""
    user_id = callback.from_user.id
    lang = await get_user_language(user_id)
    
    await state.set_state(DailyFlow.waiting_for_focus)
    
    await callback.message.edit_text(get_text("morning_prompt", lang))
    await callback.answer()

@router.callback_query(F.data == CB_CLOSE_MENU)
async def cb_close_menu(callback: CallbackQuery, state: FSMContext) -> None:
    """User finished adding focuses."""
    await state.clear()
    await callback.message.edit_text(
        callback.message.text + f"\n\n{LOCALES['morning_close_menu'][await get_user_language(callback.from_user.id)]}"
    )
    await callback.answer()



@router.callback_query(F.data == CB_CLEAR_ALL)
async def cb_clear_all(callback: CallbackQuery, state: FSMContext) -> None:
    """User wants to clear all focuses for today."""
    user_id = callback.from_user.id
    lang = await get_user_language(user_id)
    today = date.today()
    
    await clear_today_focuses(user_id, today)
    await state.clear()
    
    await callback.message.edit_text(get_text("morning_cleared", lang))
    await callback.answer()



@router.callback_query(F.data == CB_MANAGE_FOCUSES)
async def cb_manage_focuses(callback: CallbackQuery, state: FSMContext) -> None:
    """Show the list of focuses as buttons to manage them."""
    user_id = callback.from_user.id
    lang = await get_user_language(user_id)
    today = date.today()
    
    focuses = await get_today_focuses(user_id, today)
    if not focuses:
        await callback.message.edit_text(get_text("morning_cleared", lang))
        await callback.answer()
        return
        
    await callback.message.edit_text(
        text=get_text("morning_manage_prompt", lang),
        reply_markup=manage_focuses_keyboard(focuses, lang)
    )
    await callback.answer()

@router.callback_query(F.data.startswith(f"{CB_FOCUS_ACTION}:"))
async def cb_focus_action(callback: CallbackQuery, state: FSMContext) -> None:
    """Show the action menu for a specific focus."""
    user_id = callback.from_user.id
    lang = await get_user_language(user_id)
    focus_id = int(callback.data.split(":")[1])
    
    focus_item = await get_focus_item(focus_id)
    if not focus_item:
        await callback.answer("Focus not found.", show_alert=True)
        return
        
    await callback.message.edit_text(
        text=get_text("morning_action_prompt", lang, focus=focus_item["focus_text"]),
        reply_markup=focus_action_keyboard(focus_id, focus_item["is_done"], lang),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data.startswith(f"{CB_DELETE_FOCUS}:"))
async def cb_delete_focus(callback: CallbackQuery, state: FSMContext) -> None:
    """Delete a specific focus and return to the manage list."""
    user_id = callback.from_user.id
    lang = await get_user_language(user_id)
    focus_id = int(callback.data.split(":")[1])
    
    await delete_focus_item(focus_id)
    await cb_manage_focuses(callback, state)

@router.callback_query(F.data.startswith(f"{CB_TOGGLE_DONE}:"))
async def cb_toggle_focus_done(callback: CallbackQuery, state: FSMContext) -> None:
    """Toggle a specific focus and update the action menu."""
    user_id = callback.from_user.id
    lang = await get_user_language(user_id)
    focus_id = int(callback.data.split(":")[1])
    
    new_status = await toggle_focus_status(focus_id)
    
    # Refresh the action menu
    await cb_focus_action(callback, state)

@router.callback_query(F.data.startswith(f"{CB_EDIT_FOCUS}:"))
async def cb_edit_focus(callback: CallbackQuery, state: FSMContext) -> None:
    """Prompt the user for new text for a specific focus."""
    user_id = callback.from_user.id
    lang = await get_user_language(user_id)
    focus_id = int(callback.data.split(":")[1])
    
    await state.set_state(DailyFlow.waiting_for_focus_edit)
    await state.update_data(edit_focus_id=focus_id)
    
    await callback.message.edit_text(
        text=get_text("morning_edit_prompt", lang),
        reply_markup=edit_focus_cancel_keyboard(focus_id, lang)
    )
    await callback.answer()

# ── FSM: receive the focus text ────────────────────────────────────────────────

@router.message(
    DailyFlow.waiting_for_focus,
    F.text,
    ~F.text.in_([
        LOCALES["btn_morning"]["en"], LOCALES["btn_morning"]["ru"],
        LOCALES["btn_balance"]["en"], LOCALES["btn_balance"]["ru"],
        LOCALES["btn_analysis"]["en"], LOCALES["btn_analysis"]["ru"],
        LOCALES["btn_settings"]["en"], LOCALES["btn_settings"]["ru"],
    ])
)
async def handle_focus_input(message: Message, state: FSMContext) -> None:
    """
    Receive the user's typed focus objective, persist it, and confirm.
    """
    user_id  = message.from_user.id
    raw_text = message.text.strip()
    lang     = await get_user_language(user_id)

    if not raw_text:
        await message.answer(get_text("morning_prompt", lang))
        return

    # Truncate silently if the user sends a wall of text
    focus = raw_text[:500]

    # Save to state and ask for category
    await state.update_data(pending_focus_text=focus)
    await state.set_state(DailyFlow.waiting_for_focus_category)
    
    await message.answer(
        text=get_text("morning_category_prompt", lang),
        reply_markup=focus_category_keyboard(lang),
    )

@router.callback_query(
    DailyFlow.waiting_for_focus_category,
    F.data.in_([CB_CAT_WORK, CB_CAT_HEALTH, CB_CAT_PERSONAL, CB_CAT_CHORES, CB_CAT_HABIT])
)
async def cb_focus_category(callback: CallbackQuery, state: FSMContext) -> None:
    """Receive the category choice and save the focus."""
    user_id = callback.from_user.id
    lang = await get_user_language(user_id)
    today = date.today()
    
    # Map callback to category name
    cat_map = {
        CB_CAT_WORK: "work",
        CB_CAT_HEALTH: "health",
        CB_CAT_PERSONAL: "personal",
        CB_CAT_CHORES: "chores",
        CB_CAT_HABIT: "habit",
    }
    category = cat_map.get(callback.data)
    
    # Get the text we saved earlier
    data = await state.get_data()
    focus_text = data.get("pending_focus_text")
    
    if not focus_text:
        await callback.answer("Error: Focus text lost.", show_alert=True)
        await state.clear()
        return

    # Now actually save it to the DB
    await add_focus(user_id, today, focus_text, category)
    
    # Change state back to waiting for focus so they can add more
    await state.set_state(DailyFlow.waiting_for_focus)
    
    logger.info("User %s saved a morning focus item for %s with category %s.", user_id, today, category)
    
    # Map category to emoji for the confirmation text
    emoji_map = {"work": "💼", "health": "🏃‍♂️", "personal": "🎨", "chores": "🧹", "habit": "🔄"}
    emoji = emoji_map.get(category, "")
    
    await callback.message.edit_text(
        text=get_text("morning_saved", lang, focus=f"{emoji} {focus_text}"),
        reply_markup=more_focus_keyboard(lang),
    )
    await callback.answer()

@router.message(
    DailyFlow.waiting_for_focus_edit,
    F.text,
    ~F.text.in_([
        LOCALES["btn_morning"]["en"], LOCALES["btn_morning"]["ru"],
        LOCALES["btn_balance"]["en"], LOCALES["btn_balance"]["ru"],
        LOCALES["btn_analysis"]["en"], LOCALES["btn_analysis"]["ru"],
        LOCALES["btn_settings"]["en"], LOCALES["btn_settings"]["ru"],
    ])
)
async def handle_focus_edit_input(message: Message, state: FSMContext) -> None:
    """Receive the user's new text for the focus, update it, and show the manage list."""
    user_id = message.from_user.id
    lang = await get_user_language(user_id)
    raw_text = message.text.strip()
    
    if not raw_text:
        await message.answer(get_text("morning_edit_prompt", lang))
        return
        
    focus = raw_text[:500]
    
    data = await state.get_data()
    focus_id = data.get("edit_focus_id")
    
    if focus_id:
        await update_focus_text(focus_id, focus)
        
    await state.clear()
    
    # Send them back to the manage focuses list
    today = date.today()
    focuses = await get_today_focuses(user_id, today)
    
    await message.answer(
        text=get_text("morning_manage_prompt", lang),
        reply_markup=manage_focuses_keyboard(focuses, lang)
    )

