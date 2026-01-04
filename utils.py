import logging
from logging.handlers import RotatingFileHandler
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from config import LOG_FILE, BTN_BACK

def setup_logger():
    logger = logging.getLogger("bot")
    logger.setLevel(logging.INFO)
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    fh = RotatingFileHandler(LOG_FILE, maxBytes=5*1024*1024, backupCount=2, encoding='utf-8')
    fh.setFormatter(formatter)
    ch = logging.StreamHandler()
    ch.setFormatter(formatter)
    logger.addHandler(fh)
    logger.addHandler(ch)
    return logger

# Универсальная кнопка "Назад"
back_btn = KeyboardButton(text=BTN_BACK)

def get_attendance_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🔥 Я в деле!"), KeyboardButton(text="❌ Пропускаю")],
            [back_btn]
        ], resize_keyboard=True
    )

def get_back_only_keyboard():
    return ReplyKeyboardMarkup(keyboard=[[back_btn]], resize_keyboard=True)

def get_companion_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="👤 Один/Одна"), KeyboardButton(text="👫 С парой")],
            [KeyboardButton(text="🤔 Пока хз"), back_btn]
        ], resize_keyboard=True
    )

def get_challenge_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🚀 Участвую"), KeyboardButton(text="👀 Просто посмотрю")],
            [back_btn]
        ], resize_keyboard=True
    )

def get_admin_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📊 Статистика", callback_data="show_stats")],
            [InlineKeyboardButton(text="📥 Скачать CSV", callback_data="export_csv")],
            [InlineKeyboardButton(text="📣 Рассылка", callback_data="start_broadcast")],
            [InlineKeyboardButton(text="🗑 Удалить юзера", callback_data="admin_delete_user")]
        ]
    )