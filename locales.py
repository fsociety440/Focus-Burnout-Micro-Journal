"""
locales.py — All user-facing strings for EN and RU.

Usage:
    from locales import get_text, LOCALES
    text = get_text("start_greeting", lang, name="Alex")

Each key maps to a dict with 'en' and 'ru' values.
Strings may contain {placeholder} tokens for .format(**kwargs).
HTML tags are allowed (parse_mode=HTML is set globally).
"""
from typing import Any

LOCALES: dict[str, dict[str, str]] = {

    # ── Main menu buttons ──────────────────────────────────────────────────────
    "btn_morning":  {"en": "➕ Daily Focus (Morning)", "ru": "➕ Фокус дня (Утро)"},
    "btn_balance":  {"en": "📊 My Balance",             "ru": "📊 Мой баланс"},
    "btn_analysis": {"en": "🧠 Burnout Analysis (AI)",  "ru": "🧠 Анализ выгорания (ИИ)"},
    "balance_btn_analysis": {
        "en": "🧠 Burnout Analysis (AI)",
        "ru": "🧠 Анализ выгорания (ИИ)",
    },
    "balance_btn_heatmaps": {
        "en": "🗺️ Activity Heatmaps",
        "ru": "🗺️ Графики активности",
    },
    "heatmap_select": {
        "en": "Choose which map to draw:",
        "ru": "Выберите, какой график нарисовать:",
    },
    "heatmap_btn_focus": {
        "en": "🎯 Focuses (Completed)",
        "ru": "🎯 График фокусов",
    },
    "heatmap_btn_energy": {
        "en": "🔋 Energy levels",
        "ru": "🔋 График энергии",
    },
    "heatmap_loading": {
        "en": "⏳ Generating image...",
        "ru": "⏳ Рисую красивый график...",
    },
    "btn_settings": {"en": "⚙️ Settings",               "ru": "⚙️ Настройки"},

    # ── /start ─────────────────────────────────────────────────────────────────
    "start_greeting": {
        "en": (
            "👋 Hey, <b>{name}</b>! Welcome to <b>Focus & Burnout Micro-Journal</b>.\n\n"
            "I'll help you:\n"
            "• 🎯 Set one clear focus every morning\n"
            "• 🔋 Track your mental energy at midday\n"
            "• 🌙 Reflect and close the day in the evening\n"
            "• 📊 Spot burnout patterns with weekly AI analysis\n\n"
            "Use the menu below to get started ↓"
        ),
        "ru": (
            "👋 Привет, <b>{name}</b>! Добро пожаловать в <b>Focus & Burnout Micro-Journal</b>.\n\n"
            "Я помогу тебе:\n"
            "• 🎯 Ставить один чёткий фокус каждое утро\n"
            "• 🔋 Отслеживать ментальную энергию в середине дня\n"
            "• 🌙 Рефлексировать и закрывать день вечером\n"
            "• 📊 Находить паттерны выгорания с помощью ИИ\n\n"
            "Используй меню ниже ↓"
        ),
    },

    # ── Morning focus flow ─────────────────────────────────────────────────────
    "morning_prompt": {
        "en": (
            "🌅 <b>Good morning!</b>\n\n"
            "What is your <b>single main objective</b> for today?\n"
            "Write it in <b>ONE phrase</b> — clear and specific."
        ),
        "ru": (
            "🌅 <b>Доброе утро!</b>\n\n"
            "Какова твоя <b>одна главная задача</b> на сегодня?\n"
            "Напиши её <b>ОДНОЙ фразой</b> — чётко и конкретно."
        ),
    },
    "morning_saved": {
        "en": "✅ Focus saved: <i>{focus}</i>\n\nDo you want to add another?",
        "ru": "✅ Фокус сохранён: <i>{focus}</i>\n\nХочешь добавить ещё один?",
    },
    "morning_already_set": {
        "en": "📌 You already have focuses for today:\n{focus_list}\n\nWhat's next?⬇️",
        "ru": "📌Твои фокусы на сегодня:\n{focus_list}\n\nЧто делаем дальше?⬇️",
    },
    "morning_btn_change": {"en": "✏️ Change focuses", "ru": "✏️ Изменить фокусы"},
    "morning_btn_manage": {"en": "📋 Actions",         "ru": "📋 Действия"},
    "morning_btn_back":   {"en": "🔙 Back",             "ru": "🔙 Назад"},
    "morning_btn_clear":  {"en": "🗑 Clear All",        "ru": "🗑 Очистить все"},
    
    "morning_btn_edit":   {"en": "✏️ Edit",             "ru": "✏️ Изменить"},
    "morning_btn_delete": {"en": "🗑 Delete",           "ru": "🗑 Отменить"},
    "morning_btn_done":   {"en": "✅ Mark Done",        "ru": "✅ Отметить"},
    "morning_btn_undone": {"en": "❌ Mark Undone",      "ru": "❌ Снять отметку"},
    
    "morning_manage_prompt": {
        "en": "Select a focus to manage:",
        "ru": "Выбери фокус для управления:",
    },
    
    "morning_action_prompt": {
        "en": "What would you like to do with this focus?\n\n<i>{focus}</i>",
        "ru": "Что необходимо сделать с фокусом?\n\n<i>{focus}</i>",
    },
    
    "morning_edit_prompt": {
        "en": "Enter the new text for this focus:",
        "ru": "Введите новый текст для фокуса:",
    },
    
    "morning_cleared": {
        "en": "🗑 All your focuses for today have been cleared.",
        "ru": "🗑 Все фокусы на сегодня удалены.",
    },
    "morning_add_another": {"en": "➕ Add Another Focus", "ru": "➕ Добавить ещё фокус"},
    "morning_close_menu":  {"en": "✅ That's All", "ru": "✅ Это всё"},

    # ── Midday energy check-in ─────────────────────────────────────────────────
    "midday_prompt": {
        "en": "⚡ <b>Midday check-in.</b>\n\nHow is your mental / social battery right now? 🔋",
        "ru": "⚡ <b>Дневная проверка.</b>\n\nКак твоя ментальная батарейка прямо сейчас? 🔋",
    },
    "midday_btn_full":    {"en": "🟢 Full of energy",  "ru": "🟢 Заряжен(а)"},
    "midday_btn_neutral": {"en": "🟡 Neutral",         "ru": "🟡 Нейтрально"},
    "midday_btn_drain":   {"en": "🔴 Draining",        "ru": "🔴 Сливается"},
    "midday_saved": {
        "en": "Got it — noted your energy level for today 📝",
        "ru": "Принято — уровень энергии зафиксирован 📝",
    },
    "midday_no_focus": {
        "en": (
            "⚠️ You haven't set a morning focus yet today.\n"
            "Tap <b>➕ Daily Focus (Morning)</b> to start your day first."
        ),
        "ru": (
            "⚠️ Ты ещё не задал(а) утренний фокус.\n"
            "Нажми <b>➕ Фокус дня (Утро)</b>, чтобы начать день."
        ),
    },

    # ── Evening flow ───────────────────────────────────────────────────────────
    "evening_intro": {
        "en": "🌙 <b>The day is wrapping up.</b> Let's close it properly.",
        "ru": "🌙 <b>День подходит к концу.</b> Давай закроем его по-человечески.",
    },
    "evening_step_a_prompt": {
        "en": "Did you complete what you planned this morning? 🎯",
        "ru": "Ты выполнил(а) то, что планировал(а) утром? 🎯",
    },
    "evening_btn_yes":     {"en": "✅ Yes, awesome!",  "ru": "✅ Да, отлично!"},
    "evening_btn_partial": {"en": "📉 Partially",      "ru": "📉 Частично"},
    "evening_btn_no":      {"en": "❌ No",             "ru": "❌ Нет"},
    "evening_step_b_prompt": {
        "en": (
            "💡 What was your <b>main win or insight</b> today?\n\n"
            "Write freely — or tap <b>Skip</b> if you'd rather not."
        ),
        "ru": (
            "💡 Какой твой <b>главный результат или инсайт</b> сегодня?\n\n"
            "Пиши свободно — или нажми <b>Пропустить</b>, если не хочется."
        ),
    },
    "evening_btn_skip":   {"en": "⏭️ Skip",     "ru": "⏭️ Пропустить"},
    "evening_compressing": {
        "en": "✍️ Condensing your insight with AI…",
        "ru": "✍️ Сжимаю инсайт с помощью ИИ…",
    },
    "evening_saved": {
        "en": "🌙 Day closed. Rest well — tomorrow is a new start. 🙌",
        "ru": "🌙 День закрыт. Отдыхай — завтра новое начало. 🙌",
    },
    "evening_saved_with_insight": {
        "en": "🌙 Day closed.\n\n📝 <i>{insight}</i>\n\nRest well 🙌",
        "ru": "🌙 День закрыт.\n\n📝 <i>{insight}</i>\n\nОтдыхай 🙌",
    },
    "evening_no_focus": {
        "en": (
            "⚠️ You haven't logged a morning focus today, so there's nothing to close.\n"
            "Tap <b>➕ Daily Focus (Morning)</b> to start first."
        ),
        "ru": (
            "⚠️ Утренний фокус на сегодня не задан — нечего закрывать.\n"
            "Нажми <b>➕ Фокус дня (Утро)</b>, чтобы начать день."
        ),
    },

    # ── 📊 My Balance ──────────────────────────────────────────────────────────
    "balance_title": {
        "en": "📊 <b>Your Balance Dashboard</b>\n",
        "ru": "📊 <b>Твой дашборд баланса</b>\n",
    },
    "balance_today": {
        "en": "🎯 Today: <b>{completed}/{total}</b> focuses completed",
        "ru": "🎯 Сегодня: <b>{completed}/{total}</b> фокусов выполнено",
    },
    "balance_week": {
        "en": "📅 This Week: <b>{completed}/{total}</b> focuses completed",
        "ru": "📅 За неделю: <b>{completed}/{total}</b> фокусов выполнено",
    },
    "balance_month": {
        "en": "🗓 This Month: <b>{completed}/{total}</b> focuses completed",
        "ru": "🗓 За месяц: <b>{completed}/{total}</b> фокусов выполнено",
    },
    "balance_streak": {
        "en": "🔥 Current logging streak:  <b>{streak} day(s)</b>",
        "ru": "🔥 Текущая серия:  <b>{streak} дн.</b>",
    },
    "balance_low_energy_header": {
        "en": "\n🔴 <b>Days with low energy:</b>",
        "ru": "\n🔴 <b>Дни с низкой энергией:</b>",
    },
    "balance_no_low_energy": {
        "en": "\n🟢 No low-energy days in the last 30 days — great!",
        "ru": "\n🟢 Дней с низкой энергией за 30 дней нет — отлично!",
    },
    "balance_no_data": {
        "en": (
            "📭 No logs yet.\n\n"
            "Start your first morning focus with <b>➕ Daily Focus (Morning)</b>."
        ),
        "ru": (
            "📭 Пока нет записей.\n\n"
            "Начни с <b>➕ Фокус дня (Утро)</b>."
        ),
    },

    # ── 🧠 Burnout Analysis ────────────────────────────────────────────────────
    "analysis_btn_day": {"en": "📅 Today", "ru": "📅 За сегодня"},
    "analysis_btn_week": {"en": "🗓 This week", "ru": "🗓 За неделю"},
    "analysis_btn_month": {"en": "📊 This month", "ru": "📊 За месяц"},
    
    "analysis_period_prompt": {
        "en": "Select the period for AI Burnout Analysis:",
        "ru": "За какой период провести анализ выгорания?",
    },
    
    "analysis_loading": {
        "en": "🧠 <i>Analyzing your logs...</i>",
        "ru": "🧠 <i>Анализирую твои записи...</i>",
    },
    "analysis_no_data": {
        "en": (
            "📭 Not enough data yet — I need at least 1 logged day to analyse.\n\n"
            "Keep journalling and come back at the end of the week 💪"
        ),
        "ru": (
            "📭 Пока недостаточно данных — нужен хотя бы 1 день с записями.\n\n"
            "Продолжай вести журнал и возвращайся в конце недели 💪"
        ),
    },
    "analysis_error": {
        "en": "⚠️ The AI service is temporarily unavailable. Please try again later.",
        "ru": "⚠️ ИИ-сервис временно недоступен. Попробуй позже.",
    },

    # ── Settings ────────────────────────────────────────────────────────────────
    "btn_back": {
        "en": "← Back",
        "ru": "← Назад",
    },
    "settings_main": {
        "en": "⚙️ <b>Settings</b>\n\nChoose what you want to configure:",
        "ru": "⚙️ <b>Настройки</b>\n\nВыберите, что хотите настроить:",
    },
    "settings_language": {
        "en": "Select your language:",
        "ru": "Выберите ваш язык:",
    },
    "settings_timezone": {
        "en": "Select your timezone (UTC offset):",
        "ru": "Выберите ваш часовой пояс (смещение от UTC):",
    },
    "settings_push_morning": {
        "en": "Select morning notification time:",
        "ru": "Выберите время утреннего уведомления:",
    },
    "settings_push_midday": {
        "en": "Select midday notification time:",
        "ru": "Выберите время дневного уведомления:",
    },
    "settings_push_evening": {
        "en": "Select evening notification time:",
        "ru": "Выберите время вечернего уведомления:",
    },
    "settings_btn_lang": {
        "en": "🗣 Language",
        "ru": "🗣 Язык",
    },
    "settings_btn_tz": {
        "en": "🌍 Timezone",
        "ru": "🌍 Часовой пояс",
    },
    "morning_saved": {
        "en": "Focus saved! Any more?",
        "ru": "Фокус сохранен! Хотите добавить еще?",
    },
    "morning_category_prompt": {
        "en": "Select a category for this focus:",
        "ru": "К какой категории относится этот фокус?",
    },
    "cat_work": {"en": "💼 Work", "ru": "💼 Работа"},
    "cat_health": {"en": "🏃‍♂️ Health", "ru": "🏃‍♂️ Здоровье"},
    "cat_personal": {"en": "🎨 Hobby", "ru": "🎨 Хобби / Личное"},
    "cat_chores": {"en": "🧹 Chores", "ru": "🧹 Быт / Рутина"},
    "cat_habit": {"en": "🔄 Habit", "ru": "🔄 Привычка"},
    "settings_btn_push_m": {
        "en": "🌅 Morning time",
        "ru": "🌅 Время утра",
    },
    "settings_btn_push_d": {
        "en": "☀️ Midday time",
        "ru": "☀️ Время дня",
    },
    "settings_btn_push_e": {
        "en": "🌙 Evening time",
        "ru": "🌙 Время вечера",
    },
    "settings_btn_export": {
        "en": "📥 Export Data (CSV)",
        "ru": "📥 Выгрузить данные (CSV)",
    },
    "settings_export_done": {
        "en": "✅ Here is your data export!",
        "ru": "✅ Вот файл с вашими данными!",
    },
    "language_title": {
        "en": "🌐 <b>Select language:</b>",
        "ru": "🌐 <b>Выбери язык:</b>",
    },
    "language_updated": {
        "en": "✅ Language set to <b>English</b>.",
        "ru": "✅ Язык изменён на <b>Русский</b>.",
    },

    "timezone_title": {
        "en": (
            "🕐 <b>Select your UTC timezone offset.</b>\n\n"
            "This ensures your morning (9:00), midday (15:00), and evening (21:00) "
            "reminders arrive at the right local time.\n\n"
            "Current offset: <b>UTC{current:+d}</b>"
        ),
        "ru": (
            "🕐 <b>Выбери смещение UTC.</b>\n\n"
            "Это позволит доставлять утренний (9:00), дневной (15:00) и вечерний (21:00) "
            "напоминания точно по твоему местному времени.\n\n"
            "Текущее смещение: <b>UTC{current:+d}</b>"
        ),
    },
    "timezone_updated": {
        "en": "✅ Timezone set to <b>UTC{offset:+d}</b>. Reminders will now arrive at your local time.",
        "ru": "✅ Часовой пояс установлен: <b>UTC{offset:+d}</b>. Напоминания придут по твоему времени.",
    },

    # ── Generic / shared ───────────────────────────────────────────────────────
    "weekly_digest_title": {
        "en": "Weekly Balance & Burnout Digest",
        "ru": "Еженедельный дайджест баланса и выгорания",
    },
    "what_next": {
        "en": "What would you like to do next?",
        "ru": "Что делаем дальше?",
    },
    "session_expired": {
        "en": "⚠️ Session expired. Please start again.",
        "ru": "⚠️ Сессия истекла. Пожалуйста, начни сначала.",
    },
    "unknown_command": {
        "en": "I didn't understand that. Use the menu buttons below 👇",
        "ru": "Не понял тебя. Используй кнопки меню ниже 👇",
    },
}


def get_text(key: str, lang: str = "en", **kwargs: Any) -> str:
    """
    Return the localised string for *key* in *lang*, formatted with **kwargs.

    Falls back to 'en' if the key or lang is missing, so the bot never
    crashes due to a missing translation.
    """
    entry = LOCALES.get(key, {})
    template = entry.get(lang) or entry.get("en") or f"[{key}]"
    try:
        return template.format(**kwargs)
    except KeyError:
        return template
