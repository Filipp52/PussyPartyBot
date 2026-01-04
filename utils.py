from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from config import BTN_BACK, BTN_CANCEL

def get_control_row():
    return [KeyboardButton(text=BTN_BACK), KeyboardButton(text=BTN_CANCEL)]

def get_attendance_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🔥 Я в деле!"), KeyboardButton(text="❌ Я факапнул этот шанс")],
            get_control_row()
        ], resize_keyboard=True
    )

def get_back_cancel_keyboard():
    return ReplyKeyboardMarkup(keyboard=[get_control_row()], resize_keyboard=True)

def get_companion_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="👤 Один/Одна"), KeyboardButton(text="👫 С парой")],
            get_control_row()
        ], resize_keyboard=True
    )

def get_challenge_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🚀 Участвую"), KeyboardButton(text="👀 Просто посмотрю")],
            get_control_row()
        ], resize_keyboard=True
    )

def get_admin_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📊 Статистика", callback_data="show_stats")],
            [InlineKeyboardButton(text="📥 Скачать CSV", callback_data="export_csv")],
            [InlineKeyboardButton(text="📢 Объявление ВСЕМ", callback_data="broadcast_announcement")],
            # Кнопка приглашения (картинка + старт опроса)
            [InlineKeyboardButton(text="💌 Выслать приглашение (по ID)", callback_data="start_invite_broadcast")],
            # Новая кнопка (просто сообщение конкретным людям)
            [InlineKeyboardButton(text="📨 Сообщение списку ID", callback_data="start_target_mail")],
            [InlineKeyboardButton(text="🗑 Удалить юзера", callback_data="admin_delete_user")]
        ]
    )