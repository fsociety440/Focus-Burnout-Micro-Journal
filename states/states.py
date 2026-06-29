"""
states/states.py — FSM state groups for Focus & Burnout Micro-Journal.

State machine overview
──────────────────────

DailyFlow
│
├─ waiting_for_focus
│    Entered when:
│      • User taps "➕ Daily Focus (Morning)" button, OR
│      • APScheduler morning push fires (set programmatically via StorageKey).
│    Exited when:
│      • User sends any non-empty text message → saved as morning_focus.
│
└─ waiting_for_insight
     Entered when:
       • User taps one of the evening completion inline buttons (✅/📉/❌).
     Exited when:
       • User sends text → optionally AI-compressed → saved as evening_insight.
       • User taps the "Skip" inline button → evening_insight left NULL.
"""
from aiogram.fsm.state import State, StatesGroup


class DailyFlow(StatesGroup):
    """
    Single FSM group covering both text-input steps of the daily workflow.

    Using one group keeps the state namespace consistent and makes it easy
    for the scheduler to programmatically set the morning state via
    aiogram's FSM storage without importing separate group classes.
    """

    # Morning: waiting for the user's single main objective of the day.
    waiting_for_focus = State()
    waiting_for_focus_category = State()
    waiting_for_focus_edit = State()

    # Evening Step B: waiting for the user's key win or insight of the day.
    waiting_for_insight = State()
