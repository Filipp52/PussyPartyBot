import logging
from logging.handlers import RotatingFileHandler
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from config import LOG_FILE


def setup_logger():
    """Настраивает логирование в файл и консоль"""
    logger = logging.getLogger("bot")
    logger.setLevel(logging.INFO)

    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')

    # Запись в файл (до 5 МБ)
    fh = RotatingFileHandler(LOG_FILE, maxBytes=5 * 1024 * 1024, backupCount=2, encoding='utf-8')
    fh.setFormatter(formatter)

    # Вывод в консоль
    ch = logging.StreamHandler()
    ch.setFormatter(formatter)

    logger.addHandler(fh)
    logger.addHandler(ch)
    return logger


# --- Клавиатуры ---
def get_attendance_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="🔥 Я в деле!"), KeyboardButton(text="❌ Пропускаю")]],
        resize_keyboard=True, one_time_keyboard=True
    )


def get_companion_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="👤 Один/Одна"), KeyboardButton(text="👫 С парой")],
            [KeyboardButton(text="🤔 Пока хз")]
        ],
        resize_keyboard=True, one_time_keyboard=True
    )


def get_challenge_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="🚀 Участвую"), KeyboardButton(text="👀 Просто посмотрю")]],
        resize_keyboard=True, one_time_keyboard=True
    )


def get_admin_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📊 Статистика", callback_data="show_stats")],
            [InlineKeyboardButton(text="📥 Скачать CSV", callback_data="export_csv")],
            [InlineKeyboardButton(text="📣 Сделать рассылку", callback_data="start_broadcast")]
        ]
    )