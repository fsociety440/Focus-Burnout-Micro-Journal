"""
services/openrouter.py — Async OpenRouter AI client.

Exposed functions
─────────────────
get_burnout_analysis(logs_text, lang) -> str
    Send the user's formatted 7-day journal to the AI and return a
    short burnout-coach breakdown.

compress_insight(text, lang) -> str
    Condense a long (>150 chars) evening insight into 1-2 sentences.

Fallback logic
──────────────
Both functions iterate through config.OPENROUTER_MODELS in order.
If a model returns a non-200 HTTP status or raises an exception,
the next model is tried immediately.  If ALL models fail, a safe
fallback string is returned so the bot never crashes the user flow.
"""
import logging
import re

import aiohttp
import config

logger = logging.getLogger(__name__)

# ── Shared request headers ─────────────────────────────────────────────────────
_HEADERS = {
    "Authorization": f"Bearer {config.OPENROUTER_API_KEY}",
    "Content-Type":  "application/json",
    "HTTP-Referer":  "https://t.me/FocusBurnoutJournalBot",
    "X-Title":       "Focus & Burnout Micro-Journal",
}

# Timeout for AI calls — generous enough for busy free models.
_TIMEOUT = aiohttp.ClientTimeout(total=40)


# ── Internal helper ────────────────────────────────────────────────────────────

async def _call_openrouter(
    system_prompt: str,
    user_message: str,
    max_tokens: int = 600,
    temperature: float = 0.7,
) -> str | None:
    """
    Iterate through the model fallback list and return the first successful
    AI response.

    Returns None if every model in the list fails, letting the caller decide
    on the user-facing fallback string.
    """
    for model_id in config.OPENROUTER_MODELS:
        payload = {
            "model": model_id,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user",   "content": user_message},
            ],
            "max_tokens":  max_tokens,
            "temperature": temperature,
        }

        try:
            async with aiohttp.ClientSession(headers=_HEADERS) as session:
                async with session.post(
                    config.OPENROUTER_API_URL,
                    json=payload,
                    timeout=_TIMEOUT,
                ) as response:
                    if response.status != 200:
                        body = await response.text()
                        logger.warning(
                            "OpenRouter model %s returned HTTP %s: %s",
                            model_id, response.status, body[:300],
                        )
                        continue  # try next model

                    data = await response.json()
                    content: str = (
                        data.get("choices", [{}])[0]
                        .get("message", {})
                        .get("content", "")
                        .strip()
                    )
                    if not content:
                        logger.warning("Model %s returned empty content.", model_id)
                        continue

                    logger.info("OpenRouter: got response from model %s.", model_id)
                    return content

        except aiohttp.ClientError as exc:
            logger.warning("Network error with model %s: %s", model_id, exc)
            continue
        except Exception:
            logger.exception("Unexpected error with model %s", model_id)
            continue

    logger.error("All OpenRouter models exhausted without a valid response.")
    return None


# ── Public API ─────────────────────────────────────────────────────────────────

def _sanitise_html(text: str) -> str:
    """
    Normalise AI output so it's safe for aiogram's HTML parse mode.

    • Convert **bold** markdown to <b>bold</b>
    • Strip bare # heading markers (## Heading → stripped prefix)
    """
    text = re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"^#+\s*", "", text, flags=re.MULTILINE)
    return text


async def get_burnout_analysis(logs_text: str, lang: str = "en", period_name: str = "week") -> str:
    """
    Generate a short burnout-coach analysis for the user.

    Args:
        logs_text: Pre-formatted table of the daily logs.
        lang:      User's UI language ('en' or 'ru').
        period_name: 'day', 'week', or 'month'

    Returns:
        HTML-safe AI response string, or a localised error message.
    """
    system_prompt = config.get_burnout_analysis_prompt(lang, period_name)

    result = await _call_openrouter(
        system_prompt=system_prompt,
        user_message=logs_text,
        max_tokens=450,   # ~600 chars target → safe headroom
        temperature=0.7,
    )

    if result is None:
        return (
            "⚠️ The AI service is temporarily unavailable. Please try again later."
            if lang == "en"
            else "⚠️ ИИ-сервис временно недоступен. Попробуй позже."
        )

    return _sanitise_html(result)


async def compress_insight(text: str, lang: str = "en") -> str:
    """
    Condense a long evening insight (>150 chars) into 1-2 powerful sentences.

    Args:
        text: The user's raw evening insight text.
        lang: User's UI language (passed to config prompt factory).

    Returns:
        Compressed insight string, or a truncated version of the original
        if all AI models fail (so saving to DB is never blocked).
    """
    system_prompt = config.get_compress_insight_prompt()

    result = await _call_openrouter(
        system_prompt=system_prompt,
        user_message=text,
        max_tokens=120,
        temperature=0.5,
    )

    if result is None:
        # Hard fallback: truncate gracefully — data is never lost.
        logger.warning("Insight compression failed; using truncated original.")
        return text[:300] + "…" if len(text) > 300 else text

    return result
