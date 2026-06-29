"""
keyboards/inline.py — All inline keyboards for the bot.

Callback data conventions
──────────────────────────
  midday_energy:<value>     value ∈ {1, 0, -1}
  evening_done:<value>      value ∈ {1, 0, -1}
  evening_skip              skip evening insight
  settings_main             back to settings root
  settings_language         open language picker
  settings_timezone         open timezone picker
  set_lang:<code>           code ∈ {"en", "ru"}
  set_tz:<offset>           offset ∈ -12..14  (integer as string)
"""
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from locales import LOCALES

# ── Callback data prefix constants (used by handlers for filtering) ────────────
CB_MIDDAY_ENERGY  = "midday_energy"
CB_EVENING_DONE   = "evening_done"
CB_EVENING_SKIP   = "evening_skip"
CB_SETTINGS_MAIN  = "settings_main"
CB_SETTINGS_LANG  = "settings_language"
CB_SETTINGS_TZ    = "settings_timezone"
CB_SETTINGS_PUSH_M = "settings_push_m"
CB_SETTINGS_PUSH_D = "settings_push_d"
CB_SETTINGS_PUSH_E = "settings_push_e"
CB_EXPORT_DATA    = "export_data"
CB_SET_LANG       = "set_lang"
CB_SET_TZ         = "set_tz"
CB_SET_PUSH       = "set_push"
CB_CHANGE_FOCUS   = "change_focus"
CB_CLEAR_ALL      = "clear_all"
CB_MANAGE_FOCUSES = "manage_focuses"
CB_FOCUS_ACTION   = "focus_action"
CB_EDIT_FOCUS     = "edit_focus"
CB_DELETE_FOCUS   = "delete_focus"
CB_TOGGLE_DONE    = "toggle_done"
CB_ADD_ANOTHER    = "add_another"
CB_CLOSE_MENU     = "close_menu"
CB_TOGGLE_FOCUS   = "toggle_focus"

CB_HEATMAP_MENU   = "heatmap_menu"
CB_HEATMAP_FOCUS  = "heatmap_focus"
CB_HEATMAP_ENERGY = "heatmap_energy"

CB_CAT_WORK       = "cat_work"
CB_CAT_HEALTH     = "cat_health"
CB_CAT_PERSONAL   = "cat_personal"
CB_CAT_CHORES     = "cat_chores"
CB_CAT_HABIT      = "cat_habit"

CB_ANALYSIS_PERIOD = "analysis_period"


# ── Morning focus ─────────────────────────────────────────────────────────────

def change_focus_keyboard(lang: str = "en") -> InlineKeyboardMarkup:
    """Inline keyboard shown when the user already set a focus, offering a change option."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=LOCALES["morning_btn_change"][lang],
                    callback_data=CB_CHANGE_FOCUS,
                )
            ],
            [
                InlineKeyboardButton(
                    text=LOCALES["morning_btn_back"][lang],
                    callback_data=CB_BACK_FOCUS,
                )
            ],
        ]
    )


def more_focus_keyboard(lang: str = "en") -> InlineKeyboardMarkup:
    """Inline keyboard shown after saving a focus to add another or finish."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=LOCALES["morning_add_another"][lang],
                    callback_data=CB_ADD_ANOTHER,
                )
            ],
            [
                InlineKeyboardButton(
                    text=LOCALES["morning_btn_manage"][lang],
                    callback_data=CB_MANAGE_FOCUSES,
                )
            ],
            [
                InlineKeyboardButton(
                    text=LOCALES["morning_btn_clear"][lang],
                    callback_data=CB_CLEAR_ALL,
                )
            ],
            [
                InlineKeyboardButton(
                    text=LOCALES["morning_btn_back"][lang],
                    callback_data=CB_CLOSE_MENU,
                )
            ],
        ]
    )

def focus_category_keyboard(lang: str = "en") -> InlineKeyboardMarkup:
    """Keyboard for selecting a focus category."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=LOCALES["cat_work"][lang], callback_data=CB_CAT_WORK),
                InlineKeyboardButton(text=LOCALES["cat_health"][lang], callback_data=CB_CAT_HEALTH),
            ],
            [
                InlineKeyboardButton(text=LOCALES["cat_personal"][lang], callback_data=CB_CAT_PERSONAL),
                InlineKeyboardButton(text=LOCALES["cat_chores"][lang], callback_data=CB_CAT_CHORES),
            ],
            [
                InlineKeyboardButton(text=LOCALES["cat_habit"][lang], callback_data=CB_CAT_HABIT),
            ],
        ]
    )

def manage_focuses_keyboard(focuses: list, lang: str = "en") -> InlineKeyboardMarkup:
    """Shows all focuses as buttons to manage them."""
    buttons = []
    
    for item in focuses:
        prefix = "✅ " if item["is_done"] else "❌ "
        text = prefix + item["focus_text"]
        if len(text) > 40:
            text = text[:37] + "..."
            
        buttons.append([
            InlineKeyboardButton(
                text=text,
                callback_data=f"{CB_FOCUS_ACTION}:{item['id']}",
            )
        ])
        
    buttons.append([
        InlineKeyboardButton(
            text=LOCALES["morning_btn_back"][lang],
            callback_data=CB_CLOSE_MENU,
        )
    ])
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def focus_action_keyboard(focus_id: int, is_done: bool, lang: str = "en") -> InlineKeyboardMarkup:
    """Action menu for a specific focus: Edit, Delete, Toggle, Back."""
    toggle_text = LOCALES["morning_btn_undone"][lang] if is_done else LOCALES["morning_btn_done"][lang]
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=LOCALES["morning_btn_edit"][lang],
                    callback_data=f"{CB_EDIT_FOCUS}:{focus_id}",
                ),
                InlineKeyboardButton(
                    text=LOCALES["morning_btn_delete"][lang],
                    callback_data=f"{CB_DELETE_FOCUS}:{focus_id}",
                )
            ],
            [
                InlineKeyboardButton(
                    text=toggle_text,
                    callback_data=f"{CB_TOGGLE_DONE}:{focus_id}",
                )
            ],
            [
                InlineKeyboardButton(
                    text=LOCALES["morning_btn_back"][lang],
                    callback_data=CB_MANAGE_FOCUSES,
                )
            ]
        ]
    )

def edit_focus_cancel_keyboard(focus_id: int, lang: str = "en") -> InlineKeyboardMarkup:
    """Shows a back button when editing a focus text."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=LOCALES["morning_btn_back"][lang],
                    callback_data=f"{CB_FOCUS_ACTION}:{focus_id}",
                )
            ]
        ]
    )

# ── Burnout Analysis ──────────────────────────────────────────────────────────

def balance_keyboard(lang: str = "en") -> InlineKeyboardMarkup:
    """Balance dashboard options."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=LOCALES["balance_btn_heatmaps"][lang],
                    callback_data=CB_HEATMAP_MENU,
                )
            ],
        ]
    )

def heatmap_keyboard(lang: str = "en") -> InlineKeyboardMarkup:
    """Options for which heatmap to generate."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=LOCALES["heatmap_btn_focus"][lang],
                    callback_data=CB_HEATMAP_FOCUS,
                )
            ],
            [
                InlineKeyboardButton(
                    text=LOCALES["heatmap_btn_energy"][lang],
                    callback_data=CB_HEATMAP_ENERGY,
                )
            ],
        ]
    )

def analysis_period_keyboard(lang: str = "en") -> InlineKeyboardMarkup:
    """Keyboard for selecting the period of AI burnout analysis."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=LOCALES["analysis_btn_day"][lang],
                    callback_data=f"{CB_ANALYSIS_PERIOD}:1",
                )
            ],
            [
                InlineKeyboardButton(
                    text=LOCALES["analysis_btn_week"][lang],
                    callback_data=f"{CB_ANALYSIS_PERIOD}:7",
                )
            ],
            [
                InlineKeyboardButton(
                    text=LOCALES["analysis_btn_month"][lang],
                    callback_data=f"{CB_ANALYSIS_PERIOD}:30",
                )
            ]
        ]
    )

# ── Midday energy check-in ─────────────────────────────────────────────────────

def midday_keyboard(lang: str = "en") -> InlineKeyboardMarkup:
    """Three-button horizontal row for the midday energy check-in (legacy/fallback)."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=LOCALES["midday_btn_full"][lang],
                    callback_data=f"{CB_MIDDAY_ENERGY}:1",
                ),
                InlineKeyboardButton(
                    text=LOCALES["midday_btn_neutral"][lang],
                    callback_data=f"{CB_MIDDAY_ENERGY}:0",
                ),
                InlineKeyboardButton(
                    text=LOCALES["midday_btn_drain"][lang],
                    callback_data=f"{CB_MIDDAY_ENERGY}:-1",
                ),
            ]
        ]
    )

def midday_focus_keyboard(focus_items: list, lang: str = "en") -> InlineKeyboardMarkup:
    """Combines focus item toggles and midday energy check-in buttons."""
    buttons = []
    
    # 1. Focus toggles (one per row)
    for item in focus_items:
        prefix = "✅ " if item["is_done"] else "❌ "
        # Truncate text if it's too long
        text = prefix + item["focus_text"]
        if len(text) > 40:
            text = text[:37] + "..."
            
        buttons.append([
            InlineKeyboardButton(
                text=text,
                callback_data=f"{CB_TOGGLE_FOCUS}:{item['id']}",
            )
        ])
        
    # 2. Energy check-in buttons (single row)
    buttons.append([
        InlineKeyboardButton(
            text=LOCALES["midday_btn_full"][lang],
            callback_data=f"{CB_MIDDAY_ENERGY}:1",
        ),
        InlineKeyboardButton(
            text=LOCALES["midday_btn_neutral"][lang],
            callback_data=f"{CB_MIDDAY_ENERGY}:0",
        ),
        InlineKeyboardButton(
            text=LOCALES["midday_btn_drain"][lang],
            callback_data=f"{CB_MIDDAY_ENERGY}:-1",
        ),
    ])
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)


# ── Evening Step A: completion status ─────────────────────────────────────────

def evening_step_a_keyboard(lang: str = "en") -> InlineKeyboardMarkup:
    """Three-button row for 'did you complete today's focus?'"""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=LOCALES["evening_btn_yes"][lang],
                    callback_data=f"{CB_EVENING_DONE}:1",
                ),
                InlineKeyboardButton(
                    text=LOCALES["evening_btn_partial"][lang],
                    callback_data=f"{CB_EVENING_DONE}:0",
                ),
                InlineKeyboardButton(
                    text=LOCALES["evening_btn_no"][lang],
                    callback_data=f"{CB_EVENING_DONE}:-1",
                ),
            ]
        ]
    )


# ── Evening Step B: skip insight ───────────────────────────────────────────────

def evening_skip_keyboard(lang: str = "en") -> InlineKeyboardMarkup:
    """Single 'Skip' button shown while waiting for the evening insight text."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=LOCALES["evening_btn_skip"][lang],
                    callback_data=CB_EVENING_SKIP,
                )
            ]
        ]
    )


# ── Settings root ─────────────────────────────────────────────────────────────

def settings_main_keyboard(lang: str = "en") -> InlineKeyboardMarkup:
    """Main settings menu."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=LOCALES["settings_btn_lang"][lang], callback_data=CB_SETTINGS_LANG),
                InlineKeyboardButton(text=LOCALES["settings_btn_tz"][lang], callback_data=CB_SETTINGS_TZ),
            ],
            [
                InlineKeyboardButton(text=LOCALES["settings_btn_push_m"][lang], callback_data=CB_SETTINGS_PUSH_M),
            ],
            [
                InlineKeyboardButton(text=LOCALES["settings_btn_push_d"][lang], callback_data=CB_SETTINGS_PUSH_D),
            ],
            [
                InlineKeyboardButton(text=LOCALES["settings_btn_push_e"][lang], callback_data=CB_SETTINGS_PUSH_E),
            ],
            [
                InlineKeyboardButton(text=LOCALES["settings_btn_export"][lang], callback_data=CB_EXPORT_DATA),
            ],
            [
                InlineKeyboardButton(text=LOCALES["btn_back"][lang], callback_data=CB_CLOSE_MENU)
            ]
        ]
    )

def push_time_keyboard(time_type: str, lang: str = "en") -> InlineKeyboardMarkup:
    """Keyboard to select a notification hour (0-23)."""
    buttons = []
    # Create 4 rows of 6 hours
    for row in range(4):
        row_buttons = []
        for col in range(6):
            hour = row * 6 + col
            row_buttons.append(
                InlineKeyboardButton(
                    text=f"{hour:02d}:00",
                    callback_data=f"{CB_SET_PUSH}:{time_type}:{hour}"
                )
            )
        buttons.append(row_buttons)
        
    buttons.append([InlineKeyboardButton(text=LOCALES["btn_back"][lang], callback_data=CB_SETTINGS_MAIN)])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


# ── Language picker ────────────────────────────────────────────────────────────

def language_keyboard(current_lang: str = "en", is_onboarding: bool = False) -> InlineKeyboardMarkup:
    """EN / RU toggle with a checkmark on the active choice."""
    def _label(code: str, label: str) -> str:
        return f"✅ {label}" if code == current_lang else label

    cb_suffix = ":start" if is_onboarding else ""

    buttons = [
        [
            InlineKeyboardButton(
                text=_label("en", "🇬🇧 English"),
                callback_data=f"{CB_SET_LANG}:en{cb_suffix}",
            ),
            InlineKeyboardButton(
                text=_label("ru", "🇷🇺 Русский"),
                callback_data=f"{CB_SET_LANG}:ru{cb_suffix}",
            ),
        ]
    ]

    if not is_onboarding:
        buttons.append([
            InlineKeyboardButton(
                text=LOCALES["btn_back"][current_lang],
                callback_data=CB_SETTINGS_MAIN,
            )
        ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


# ── Timezone picker ────────────────────────────────────────────────────────────
# Offsets from UTC-12 to UTC+14 in steps of 1 hour.
# Rendered as a scrollable 3-column grid of buttons.

_ALL_OFFSETS: list[int] = list(range(-12, 15))  # -12 … +14


def timezone_keyboard(current_tz: int = 0, lang: str = "en") -> InlineKeyboardMarkup:
    """
    Grid of UTC offset buttons.  The currently selected offset gets a ✅ prefix.
    Buttons are arranged in rows of 3 for readability.
    """
    buttons: list[InlineKeyboardButton] = []
    for offset in _ALL_OFFSETS:
        label = f"UTC{offset:+d}"
        if offset == current_tz:
            label = f"✅ {label}"
        buttons.append(
            InlineKeyboardButton(
                text=label,
                callback_data=f"{CB_SET_TZ}:{offset}",
            )
        )

    # Pack into rows of 4
    rows = [buttons[i : i + 4] for i in range(0, len(buttons), 4)]

    # Back button at the bottom
    rows.append(
        [
            InlineKeyboardButton(
                text=LOCALES["btn_back"][lang],
                callback_data=CB_SETTINGS_MAIN,
            )
        ]
    )

    return InlineKeyboardMarkup(inline_keyboard=rows)
