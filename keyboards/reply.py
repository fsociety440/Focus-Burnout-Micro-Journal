"""
keyboards/reply.py — Persistent reply keyboard (main menu).

The 2×2 grid is always visible at the bottom of the chat.
Button labels are pulled from LOCALES so language-switching
automatically reflects in the keyboard when the bot re-sends it.
"""
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from locales import LOCALES


def main_menu_keyboard(lang: str = "en") -> ReplyKeyboardMarkup:
    """Return the 2×2 persistent main-menu reply keyboard."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=LOCALES["btn_morning"][lang]),
                KeyboardButton(text=LOCALES["btn_balance"][lang]),
            ],
            [
                KeyboardButton(text=LOCALES["btn_analysis"][lang]),
                KeyboardButton(text=LOCALES["btn_settings"][lang]),
            ],
        ],
        resize_keyboard=True,
        persistent=True,
        input_field_placeholder=(
            "Write your focus…" if lang == "en" else "Напиши свой фокус…"
        ),
    )
