import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# 1. Базовая директория и путь к .env
BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"

# 2. Загрузка конфига
load_dotenv(dotenv_path=ENV_PATH)

BOT_TOKEN = os.getenv("BOT_TOKEN")
RAW_ADMIN_ID = os.getenv("ADMIN_ID")

# 3. Валидация
if not BOT_TOKEN:
    print(f"❌ КРИТИЧЕСКАЯ ОШИБКА: Не найден BOT_TOKEN. Проверь файл: {ENV_PATH}")
    sys.exit(1)

try:
    ADMIN_ID = int(RAW_ADMIN_ID)
except (TypeError, ValueError):
    print(f"❌ КРИТИЧЕСКАЯ ОШИБКА: ADMIN_ID ('{RAW_ADMIN_ID}') должен быть числом.")
    sys.exit(1)

# 4. Пути (PNG формат)
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"

# Автосоздание папок
DATA_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)

INVITE_IMAGE = DATA_DIR / "invite.png"  # ТЕПЕРЬ PNG
CSV_FILE = DATA_DIR / "responses.csv"
DATABASE_FILE = DATA_DIR / "database.db"
LOG_FILE = LOGS_DIR / "bot.log"

# 5. Тексты
MESSAGES = {
    "welcome": (
        "Привет! Это Филипп.\n\n"
        "У меня скоро днюха, и я решил не делать скучное застолье. "
        "Мы делаем B-DAY: ON THE Aggressive Excellence у меня дома.\n\n"
        "Это повод собраться трушной компанией и с кайфом провести время. "
        "Будет громко, весело и максимально сочно.\n\n"
        "👇 Заполни опрос ниже. Let's fucking go!"
    ),
    "question_1": "🎯 Вопрос 1: Имя\n\n«Представься. Как тебя записать в список приглашенных?»",
    "question_2": "🎯 Вопрос 2: Придешь?\n\nТы в деле?",
    "answer_yes": "🔥 Я в деле!",
    "answer_no": "❌ Пропускаю",
    "question_3": "🎯 Вопрос 3: Алкоголь\n\n«Liquidity check. Что будешь пить? (Виски, Вино, Текила, Свое?)»",
    "question_4": "🎯 Вопрос 4: Пара\n\nТы будешь один/одна или с парой?",
    "question_5": "🎯 Вопрос 5: The Challenge\n\nУ нас будет конкурс с призами. Участвуешь?",
    "final": "✅ Принято. Жди инфу ближе к дате. See you!",
    "admin_notification": (
        "🚨 НОВАЯ ЗАЯВКА!\n\n"
        "👤 Кто: {name}\n"
        "✅ Статус: {attendance}\n"
        "🍷 Алко: {alcohol}\n"
        "👫 Пара: {companion}\n"
        "🔥 Конкурс: {challenge}\n"
        "🔗 Username: @{username}"
    )
}