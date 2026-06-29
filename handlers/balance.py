"""
handlers/balance.py — 📊 My Balance: instant local stats panel.

No AI is involved — all computations are pure SQL aggregations
executed in get_balance_stats() inside db_manager.py.

Displayed data:
    • % of morning focuses completed (focus_done = 1) over last 30 days
    • Current consecutive-day logging streak
    • List of dates in the last 30 days where energy_midday = -1 (🔴)
"""
import logging
from datetime import date

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, BufferedInputFile

from database.db_manager import get_balance_stats, get_user_language, get_all_logs_for_export
from keyboards.inline import balance_keyboard, heatmap_keyboard, CB_HEATMAP_MENU, CB_HEATMAP_FOCUS, CB_HEATMAP_ENERGY
from keyboards.reply import main_menu_keyboard
from locales import LOCALES, get_text
from services.heatmap import generate_heatmap_bytes

logger = logging.getLogger(__name__)
router = Router(name="balance")


@router.message(
    F.text.in_([LOCALES["btn_balance"]["en"], LOCALES["btn_balance"]["ru"]])
)
async def handle_balance(message: Message, state: FSMContext) -> None:
    """Fetch user logs and calculate balance statistics."""
    await state.clear()
    
    user_id = message.from_user.id
    lang    = await get_user_language(user_id)

    stats = await get_balance_stats(user_id)

    # No data at all yet
    if stats["month_total"] == 0 and stats["streak"] == 0:
        await message.answer(get_text("balance_no_data", lang))
        return

    lines: list[str] = [get_text("balance_title", lang)]

    lines.append(
        get_text(
            "balance_today",
            lang,
            completed=stats["today_completed"],
            total=stats["today_total"],
        )
    )
    lines.append(
        get_text(
            "balance_week",
            lang,
            completed=stats["week_completed"],
            total=stats["week_total"],
        )
    )
    lines.append(
        get_text(
            "balance_month",
            lang,
            completed=stats["month_completed"],
            total=stats["month_total"],
        )
    )
    lines.append("")
    lines.append(get_text("balance_streak", lang, streak=stats["streak"]))

    low_energy: list[date] = stats["low_energy_dates"]
    if low_energy:
        lines.append(get_text("balance_low_energy_header", lang))
        for d in sorted(low_energy):
            lines.append(f"  • {d.strftime('%d %b %Y')}")
    else:
        lines.append(get_text("balance_no_low_energy", lang))

    await message.answer(
        text="\n".join(lines),
        reply_markup=balance_keyboard(lang),
    )
    logger.info("User %s viewed balance stats.", user_id)

@router.callback_query(F.data == CB_HEATMAP_MENU)
async def cb_heatmap_menu(callback: CallbackQuery) -> None:
    """Show options for which heatmap to generate."""
    lang = await get_user_language(callback.from_user.id)
    await callback.message.edit_reply_markup(reply_markup=heatmap_keyboard(lang))
    await callback.answer()

@router.callback_query(F.data.in_([CB_HEATMAP_FOCUS, CB_HEATMAP_ENERGY]))
async def cb_generate_heatmap(callback: CallbackQuery) -> None:
    """Generate and send the requested heatmap."""
    user_id = callback.from_user.id
    lang = await get_user_language(user_id)
    
    # Notify user that image generation takes a moment
    await callback.answer(get_text("heatmap_loading", lang))
    
    logs = await get_all_logs_for_export(user_id)
    if not logs:
        await callback.answer("No data found.", show_alert=True)
        return
        
    data_dict = {}
    import json
    
    is_focus = (callback.data == CB_HEATMAP_FOCUS)
    title = "Completed Focuses" if is_focus else "Energy Levels"
    cmap = "Greens" if is_focus else "RdYlGn"
    
    for row in logs:
        d = row["date"]
        if is_focus:
            focuses = json.loads(row["focuses"]) if isinstance(row["focuses"], str) else row["focuses"]
            completed = sum(1 for f in focuses if f["is_done"])
            data_dict[d] = float(completed)
        else:
            energy = row["energy_midday"]
            if energy is not None:
                # Map -1 (low) to 0, 0 (neutral) to 0.5, 1 (high) to 1.0 for color mapping
                val = (energy + 1.0) / 2.0
                data_dict[d] = val
                
    # Generate image
    import asyncio
    loop = asyncio.get_event_loop()
    try:
        # Pass vmax=1.0 for absolute energy scale, None for relative focus scale
        vmax = None if is_focus else 1.0
        
        # Run in executor to avoid blocking the event loop
        img_bytes = await loop.run_in_executor(None, generate_heatmap_bytes, data_dict, title, cmap, vmax)
        
        file = BufferedInputFile(img_bytes, filename=f"heatmap_{user_id}.png")
        await callback.message.answer_photo(photo=file)
    except Exception as e:
        logger.exception("Failed to generate heatmap")
        await callback.message.answer("Error generating heatmap.")

