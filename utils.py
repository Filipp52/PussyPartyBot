from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from config import MESSAGES


def get_attendance_keyboard():
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="✅ Да"), KeyboardButton(text="❌ Нет")]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )
    return keyboard


def get_companion_keyboard():
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🎯 Один/одна"), KeyboardButton(text="👫 С парой")],
            [KeyboardButton(text="🤔 Еще подумаю")]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )
    return keyboard


def get_challenge_keyboard():
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🔥 Да, я в игре!"), KeyboardButton(text="👀 Нет, я просто посмотрю")]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )
    return keyboard


def get_admin_keyboard():
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📊 Показать статистику", callback_data="show_stats")],
            [InlineKeyboardButton(text="📥 Выгрузить CSV", callback_data="export_csv")],
            [InlineKeyboardButton(text="📣 Сделать рассылку", callback_data="start_invite")]
        ]
    )
    return keyboard


def format_stats(responses):
    if not responses:
        return "📭 Пока никто не ответил."

    stats = {
        "total": len(responses),
        "coming": sum(1 for r in responses if r["attendance"] == "✅ Да"),
        "alcohol": {},
        "with_companion": sum(1 for r in responses if "С парой" in r["companion"]),
        "challenge": sum(1 for r in responses if "Да" in r["challenge"])
    }

    # Статистика по алкоголю
    for r in responses:
        if r["alcohol"]:
            alc = r["alcohol"].strip()
            if alc:
                stats["alcohol"][alc] = stats["alcohol"].get(alc, 0) + 1

    text = f"""
📊 СТАТИСТИКА Aggressive Excellence:

👥 Всего ответов: {stats['total']}
✅ Придут: {stats['coming']} чел.
👫 С парой: {stats['with_companion']} чел.
🔥 В конкурсе: {stats['challenge']} чел.

🍸 Алкогольные предпочтения:
"""
    for alc, count in stats["alcohol"].items():
        text += f"  • {alc}: {count}\n"

    if not stats["alcohol"]:
        text += "  Пока никто не указал предпочтения\n"

    text += "\n🎯 Последние 5 ответов:\n"
    for i, r in enumerate(responses[:5], 1):
        text += f"{i}. {r['name']} - {r['attendance']}\n"

    return text