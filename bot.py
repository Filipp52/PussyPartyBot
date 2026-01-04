import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import FSInputFile
import aiofiles

from config import BOT_TOKEN, ADMIN_ID, INVITE_IMAGE, MESSAGES
from database import Database
from utils import *

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Инициализация
bot = Bot(token=BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)
db = Database()


# Состояния FSM
class SurveyState(StatesGroup):
    waiting_for_name = State()
    waiting_for_attendance = State()
    waiting_for_alcohol = State()
    waiting_for_companion = State()
    waiting_for_challenge = State()


# ========== АДМИН КОМАНДЫ ==========
@dp.message(Command("admin"))
async def cmd_admin(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("⛔ Доступ запрещен")
        return

    await message.answer("🛠 Админ-панель Pussy Party Bot:", reply_markup=get_admin_keyboard())


@dp.callback_query(F.data == "show_stats")
async def show_stats(callback: types.CallbackQuery):
    responses = db.get_all_responses()
    stats_text = format_stats([dict(r) for r in responses])
    await callback.message.edit_text(stats_text)
    await callback.answer()


@dp.callback_query(F.data == "export_csv")
async def export_csv(callback: types.CallbackQuery):
    await db.export_to_csv()
    csv_file = FSInputFile("data/responses.csv")
    await callback.message.answer_document(csv_file, caption="📥 CSV файл с ответами")
    await callback.answer()


@dp.callback_query(F.data == "start_invite")
async def start_invite(callback: types.CallbackQuery):
    await callback.message.answer("📣 Режим рассылки. Отправь мне список ID через пробел:")

    @dp.message(F.from_user.id == ADMIN_ID)
    async def process_user_ids(message: types.Message):
        user_ids = message.text.strip().split()
        sent = 0
        failed = 0

        for user_id_str in user_ids:
            try:
                user_id = int(user_id_str)

                # Проверяем, не отвечал ли уже
                if db.user_has_responded(user_id):
                    await message.answer(f"⚠️ Пользователь {user_id} уже отвечал")
                    continue

                # Отправляем приглашение
                invite_photo = FSInputFile(INVITE_IMAGE)
                await bot.send_photo(
                    chat_id=user_id,
                    photo=invite_photo,
                    caption="🎉 Приглашение на Aggressive Excellence!"
                )

                # Отправляем приветствие
                await bot.send_message(
                    chat_id=user_id,
                    text=MESSAGES["welcome"]
                )

                # Первый вопрос
                await bot.send_message(
                    chat_id=user_id,
                    text=MESSAGES["question_1"]
                )

                sent += 1
                await asyncio.sleep(0.5)  # Чтобы не спамить

            except Exception as e:
                logger.error(f"Ошибка отправки {user_id_str}: {e}")
                failed += 1

        await message.answer(f"✅ Рассылка завершена:\nОтправлено: {sent}\nНе удалось: {failed}")

    await callback.answer()


# ========== ОПРОС ==========
@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    # Если пользователь уже отвечал
    if db.user_has_responded(message.from_user.id):
        await message.answer("✅ Ты уже заполнил опрос! Жди дальнейших инструкций.")
        return

    # Если админ запускает опрос для себя
    if message.from_user.id == ADMIN_ID:
        await message.answer("🛠 Используй /admin для управления ботом")
        return

    # Отправляем приглашение (если еще не было)
    invite_photo = FSInputFile(INVITE_IMAGE)
    await message.answer_photo(
        photo=invite_photo,
        caption="🎉 Приглашение на Aggressive Excellence!"
    )

    # Начинаем опрос
    await message.answer(MESSAGES["welcome"])
    await message.answer(MESSAGES["question_1"])
    await state.set_state(SurveyState.waiting_for_name)


# Вопрос 1: Имя
@dp.message(SurveyState.waiting_for_name)
async def process_name(message: types.Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer(
        MESSAGES["question_2"],
        reply_markup=get_attendance_keyboard()
    )
    await state.set_state(SurveyState.waiting_for_attendance)


# Вопрос 2: Придешь?
@dp.message(SurveyState.waiting_for_attendance)
async def process_attendance(message: types.Message, state: FSMContext):
    if message.text not in ["✅ Да", "❌ Нет"]:
        await message.answer("Пожалуйста, выбери вариант из клавиатуры ⬆️")
        return

    attendance_text = MESSAGES["answer_2_yes"] if message.text == "✅ Да" else MESSAGES["answer_2_no"]
    await state.update_data(attendance=message.text, attendance_text=attendance_text)
    await message.answer(MESSAGES["question_3"])
    await state.set_state(SurveyState.waiting_for_alcohol)


# Вопрос 3: Алкоголь
@dp.message(SurveyState.waiting_for_alcohol)
async def process_alcohol(message: types.Message, state: FSMContext):
    await state.update_data(alcohol=message.text)
    await message.answer(
        MESSAGES["question_4"],
        reply_markup=get_companion_keyboard()
    )
    await state.set_state(SurveyState.waiting_for_companion)


# Вопрос 4: С парой
@dp.message(SurveyState.waiting_for_companion)
async def process_companion(message: types.Message, state: FSMContext):
    if message.text not in ["🎯 Один/одна", "👫 С парой", "🤔 Еще подумаю"]:
        await message.answer("Пожалуйста, выбери вариант из клавиатуры ⬆️")
        return

    await state.update_data(companion=message.text)
    await message.answer(
        MESSAGES["question_5"],
        reply_markup=get_challenge_keyboard()
    )
    await state.set_state(SurveyState.waiting_for_challenge)


# Вопрос 5: Конкурс
@dp.message(SurveyState.waiting_for_challenge)
async def process_challenge(message: types.Message, state: FSMContext, bot: Bot):
    if message.text not in ["🔥 Да, я в игре!", "👀 Нет, я просто посмотрю"]:
        await message.answer("Пожалуйста, выбери вариант из клавиатуры ⬆️")
        return

    challenge_text = MESSAGES["answer_5_yes"] if "Да" in message.text else MESSAGES["answer_5_no"]
    await state.update_data(challenge=message.text, challenge_text=challenge_text)

    # Получаем все данные
    data = await state.get_data()

    # Сохраняем в БД
    response_id = await db.save_response(
        user_id=message.from_user.id,
        username=message.from_user.username,
        name=data.get("name"),
        attendance=data.get("attendance"),
        alcohol=data.get("alcohol"),
        companion=data.get("companion"),
        challenge=data.get("challenge")
    )

    # Отправляем финальное сообщение
    await message.answer(MESSAGES["final"], reply_markup=types.ReplyKeyboardRemove())

    # Отправляем уведомление админу
    notification_text = MESSAGES["admin_notification"].format(
        name=data.get("name"),
        attendance=data.get("attendance_text", data.get("attendance")),
        alcohol=data.get("alcohol", "Не указал"),
        companion=data.get("companion"),
        challenge=data.get("challenge_text", data.get("challenge")),
        user_id=message.from_user.id,
        username=message.from_user.username or "нет username"
    )

    await bot.send_message(ADMIN_ID, notification_text)

    # Сбрасываем состояние
    await state.clear()


# ========== ЗАПУСК БОТА ==========
async def main():
    logger.info("Запуск Pussy Party Bot...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())