import os
import sys
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"
load_dotenv(dotenv_path=ENV_PATH)

BOT_TOKEN = os.getenv("BOT_TOKEN")
RAW_ADMIN_ID = os.getenv("ADMIN_ID")

if not BOT_TOKEN or not RAW_ADMIN_ID:
    print(f"❌ ОШИБКА: Не найден .env. Путь: {ENV_PATH}")
    sys.exit(1)

ADMIN_ID = int(RAW_ADMIN_ID)

DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"
DATA_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)

INVITE_IMAGE = DATA_DIR / "invite.png"
DATABASE_FILE = DATA_DIR / "database.db"
CSV_FILE = DATA_DIR / "responses.csv"
LOG_FILE = LOGS_DIR / "bot.log"

BTN_BACK = "⬅️ Назад"
BTN_CANCEL = "🔄 Начать заново"

MESSAGES = {
    "welcome": (
        "Привет! Это Филипп.\n\n"
        "У меня скоро днюха, и я решил не делать скучное застолье.\n "
        "Мы делаем B-DAY: ON THE AGGRESSIVE EXCELLENCE у меня дома.\n\n"
        "Это не просто повод выпить, это повод собраться трушной компанией "
        "и с кайфом провести время под конец праздников.\n"
        "Будет громко, весело и максимально сочно.\n\n"
        "👇 Заполни опрос ниже.\n Let's fucking go!\n\n"
        "🛠 **Как пользоваться:**\n"
        "• Отвечай на вопросы прямо в чате или кнопками.\n"
        "• Ошибся в ответе? Кнопка «⬅️ Назад» вернет на шаг назад.\n"
        "• Завис? Заблудился? Жми «🔄 Начать заново».\n"
        "• Сломался? Нужно всё сбросить? Пиши /start.\n\n"
        "🚀 Let's fucking go! 🚀\n\n"
    ),
    "question_1": "🎯 Вопрос 1: Твое имя",
    "question_2": "🎯 Вопрос 2: Придешь?\n\nТы в деле?",
    "question_3": "🎯 Вопрос 3: Алкоголь\n\nКакое будешь заливать в себя топливо?\n Если да — пиши конкретно, какой яд "
                  "предпочитаешь (Виски? Текила? Что-то своё?).\n Если ты на ЗОЖе — окей, выпьем за твое здоровье, "
                  "но осуждающе».",
    "question_4": "🎯 Вопрос 4: C кем придешь?\n\nБудешь один/одна или с парой?",
    "question_5": "🎯 Вопрос 5: The Challenge\n\nУ нас будет конкурс с крутыми призами. Возьмешь \"домашнее "
                  "задание\", чтобы залететь в движ и побороться за победу?",
    "final": "✅ Готово. Твоя заявка принята.\n\n"
        "Если ты выбрал \"Да\" в пункте с ДЗ — жди, скоро скину вводные.\n"
        "Точное время пришлю ближе к дате. Будь на связи и готовься к AGGRESSIVE EXCELLENCE.\n\n"
        "See you!",
    "admin_notification": (
        "🚨 НОВАЯ ЗАЯВКА!\n\n"
        "👤 Имя: {name}\n"
        "✅ Статус: {attendance}\n"
        "🍷 Алкоголь: {alcohol}\n"
        "👫 Пара: {companion}\n"
        "🔥 Конкурс: {challenge}\n"
        "🔗 Username: @{username}\n"
        "🆔 ID: <code>{user_id}</code>"
    )
}