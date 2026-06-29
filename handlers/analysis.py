"""
handlers/analysis.py — 🧠 Burnout Analysis (AI) button handler.

Workflow
────────
1. Fetch the last 7 daily_logs rows for this user along with their focus_items.
2. Format them as plain-text: "Date | Energy | Insight | Focuses".
3. Send to OpenRouter with the burnout-coach system prompt.
4. Return the AI's text to the user.

Energy values are converted to human-readable symbols before being sent to the AI.
"""
import logging

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

from database.db_manager import get_user_language, get_logs_for_period
from keyboards.reply import main_menu_keyboard
from keyboards.inline import analysis_period_keyboard, CB_ANALYSIS_PERIOD
from locales import LOCALES, get_text
from services.openrouter import get_burnout_analysis

logger = logging.getLogger(__name__)
router = Router(name="analysis")

# Symbol maps sent to the AI — language-neutral for prompt clarity
_ENERGY_LABEL  = {1: "🟢 High",    0: "🟡 Neutral", -1: "🔴 Low",     None: "—"}


def format_logs_for_ai(logs) -> str:
    """
    Build a structured text log of the last 7 days for the AI prompt.
    """
    rows = []

    for row in logs:
        d         = row["date"].strftime("%Y-%m-%d")
        energy    = _ENERGY_LABEL.get(row["energy_midday"], "—")
        insight   = (row["evening_insight"] or "—").replace("\n", " ").strip()
        
        focuses = row["focuses"]
        if not focuses:
            focus_str = "—"
        else:
            completed_count = sum(1 for f in focuses if f["is_done"])
            focus_list = [f"({'Done' if f['is_done'] else 'To do'}) [{f.get('category') or 'none'}] {f['text']}" for f in focuses]
            focus_str = f"{completed_count}/{len(focuses)} completed: " + ", ".join(focus_list)
            
        rows.append(f"Date: {d} | Energy: {energy}")
        rows.append(f"Focuses: {focus_str}")
        rows.append(f"Insight: {insight}")
        rows.append("-" * 40)

    return "\n".join(rows)


@router.message(
    F.text.in_([LOCALES["btn_analysis"]["en"], LOCALES["btn_analysis"]["ru"]])
)
async def handle_analysis_menu(message: Message, state: FSMContext) -> None:
    """Show the period selection keyboard for burnout analysis."""
    await state.clear()
    user_id = message.from_user.id
    lang    = await get_user_language(user_id)

    await message.answer(
        text=get_text("analysis_period_prompt", lang),
        reply_markup=analysis_period_keyboard(lang),
    )

@router.callback_query(F.data.startswith(f"{CB_ANALYSIS_PERIOD}:"))
async def cb_analysis_period(callback: CallbackQuery, state: FSMContext) -> None:
    """Fetch logs for the selected period, call AI, and return the burnout analysis."""
    user_id = callback.from_user.id
    lang = await get_user_language(user_id)
    days = int(callback.data.split(":")[1])
    
    period_name = "month" if days == 30 else ("week" if days == 7 else "day")

    logs = await get_logs_for_period(user_id, days)

    if not logs:
        await callback.message.edit_text(get_text("analysis_no_data", lang))
        await callback.answer()
        return

    # Temporary "thinking" message while the AI processes
    await callback.message.edit_text(get_text("analysis_loading", lang))
    await callback.answer()

    logs_text = format_logs_for_ai(logs)
    ai_response = await get_burnout_analysis(logs_text, lang, period_name)

    if not ai_response or "⚠️" in ai_response:
        await callback.message.edit_text(get_text("analysis_error", lang))
        return

    await callback.message.edit_text(ai_response)
    logger.info("User %s received burnout analysis (%d chars).", user_id, len(ai_response))
