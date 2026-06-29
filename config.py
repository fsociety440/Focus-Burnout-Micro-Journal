"""
config.py — Load and validate environment variables from .env

All other modules import constants from here; nothing reads os.getenv directly.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# ── Resolve .env next to this file ────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env", override=True)


def _require(key: str) -> str:
    """Fetch a required env variable or raise a descriptive error."""
    value = os.getenv(key)
    if not value:
        raise ValueError(
            f"[Config] Missing required environment variable: '{key}'. "
            f"Please set it in your .env file."
        )
    return value


# ── Telegram ───────────────────────────────────────────────────────────────────
BOT_TOKEN: str = _require("BOT_TOKEN")

# ── OpenRouter ─────────────────────────────────────────────────────────────────
OPENROUTER_API_KEY: str = _require("OPENROUTER_API_KEY")

# Comma-separated list of model IDs tried in order until one succeeds.
# The default list uses three free-tier models as a robust fallback chain.
OPENROUTER_MODELS: list[str] = [
    m.strip()
    for m in os.getenv(
        "OPENROUTER_MODELS",
        (
            "meta-llama/llama-3.3-70b-instruct:free,"
            "google/gemma-4-27b-it:free,"
            "google/gemma-3-12b-it:free"
        ),
    ).split(",")
    if m.strip()
]

OPENROUTER_API_URL: str = "https://openrouter.ai/api/v1/chat/completions"

# ── PostgreSQL ─────────────────────────────────────────────────────────────────
# Full asyncpg-compatible DSN, e.g.:
#   postgresql://user:password@host:5432/dbname
DATABASE_URL: str = _require("DATABASE_URL")

# ── Scheduler push hours (local time for each user) ───────────────────────────
PUSH_MORNING_HOUR: int = 9   # morning focus prompt
PUSH_MIDDAY_HOUR: int = 15   # energy check-in
PUSH_EVENING_HOUR: int = 21  # completion + insight


# ── AI Prompt Factories ────────────────────────────────────────────────────────

def get_burnout_analysis_prompt(lang: str, period_name: str = "week") -> str:
    """
    System prompt for the burnout / balance analysis.

    The AI receives rows formatted as:
        Date | Focus | Energy | Completed | Insight
    and must reply in the user's chosen language.
    """
    lang_name = "Russian" if lang == "ru" else "English"
    
    # Translate period for the prompt context
    period_map = {
        "day": "today",
        "week": "this week",
        "month": "this month"
    }
    period = period_map.get(period_name, "this week")

    return (
        f"You are an empathetic burnout coach. "
        f"The user will send you their journal log for {period} in a table format. "
        f"Analyze it and reply in {lang_name} strictly following this structure (no markdown asterisks or hashes):\n\n"
        "🔥 Оценка выгорания: [X]/10 (where 10 is max burnout)\n"
        "📊 Обзор энергии: [Brief analysis of energy and productivity patterns]\n"
        "💡 Главные наблюдения: [Key insights from focuses and evening reflections]\n"
        "🛠 Совет коуча: [ONE precise and practical advice for work-life balance]\n\n"
        "Keep it concise (under 600 characters in total). "
        "Use HTML tags <b>text</b> for bold if needed."
    )


def get_compress_insight_prompt() -> str:
    """
    System prompt for compressing a long evening insight into 1-2 sentences.
    """
    return (
        "Condense the user's journal entry into 1-2 powerful sentences. "
        "Keep the core emotion and key takeaway. "
        "Return only the condensed text — no introductory phrases."
    )
