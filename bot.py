import asyncio
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import FSInputFile

from config import BOT_TOKEN, ADMIN_ID, INVITE_IMAGE, MESSAGES
from database import Database
from utils import setup_logger, get_admin_keyboard, get_attendance_keyboard, get_companion_keyboard, \
    get_challenge_keyboard

# Инициализация
logger = setup_logger()
bot = Bot(token=BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)
db = Database()


# FSM Состояния
class Survey(StatesGroup):
    name = State()
    attendance = State()
    alcohol = State()
    companion = State()
    challenge = State()


class AdminState(StatesGroup):
    waiting_for_ids = State()


# ==================== АДМИНКА И РАССЫЛКА ====================
@dp.message(Command("admin"))
async def admin_panel(message: types.Message):
    if message.from_user.id != ADMIN_ID: return
    await message.answer("🛠 Админка:", reply_markup=get_admin_keyboard())


@dp.callback_query(F.data == "export_csv")
async def export_data(call: types.CallbackQuery):
    if call.from_user.id != ADMIN_ID: return
    try:
        path = db.export_to_csv()
        await call.message.answer_document(FSInputFile(path), caption="📂 Данные ответов")
    except Exception as e:
        await call.message.answer(f"Ошибка экспорта: {e}")
    await call.answer()


@dp.callback_query(F.data == "show_stats")
async def show_stats(call: types.CallbackQuery):
    if call.from_user.id != ADMIN_ID: return
    responses = db.get_all_responses()
    count = len(responses)
    yes = sum(1 for r in responses if "деле" in r['attendance'])
    await call.message.answer(f"📊 Всего: {count}\n✅ Идут: {yes}")
    await call.answer()


# --- ЛОГИКА РАССЫЛКИ ---
@dp.callback_query(F.data == "start_broadcast")
async def start_broadcast(call: types.CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID: return
    await call.message.answer(
        "📝 **Режим рассылки**\n\n"
        "Пришли мне список ID пользователей (каждый с новой строки или через пробел).\n"
        "Я отправлю им приглашение и сразу начну опрос."
    )
    await state.set_state(AdminState.waiting_for_ids)
    await call.answer()


@dp.message(AdminState.waiting_for_ids)
async def process_broadcast(message: types.Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID: return

    # Парсим ID (убираем лишнее)
    raw_text = message.text.replace('\n', ' ').replace(',', ' ')
    user_ids = [x.strip() for x in raw_text.split() if x.strip().isdigit()]

    if not user_ids:
        await message.answer("❌ Не нашел ID. Попробуй еще раз.")
        return

    await message.answer(f"🚀 Начинаю рассылку на {len(user_ids)} человек...")

    success = 0
    errors = 0

    for user_id in user_ids:
        try:
            uid = int(user_id)
            # 1. Шлем фото
            if INVITE_IMAGE.exists():
                await bot.send_photo(uid, FSInputFile(INVITE_IMAGE))

            # 2. Приветствие
            await bot.send_message(uid, MESSAGES["welcome"])
            await asyncio.sleep(0.5)  # Пауза для естественности

            # 3. Первый вопрос (запускаем воронку)
            await bot.send_message(uid, MESSAGES["question_1"])

            # ВАЖНО: Мы не можем насильно переключить State пользователя,
            # если он не написал /start. Но мы можем отправить ему сообщение.
            # Пользователь ответит на имя, и бот (в handler process_name) подхватит,
            # если мы не будем требовать жесткого State.
            # НО: Чтобы все работало идеально, лучше просто ждать ответа.
            # Я сделал универсальный хендлер ниже.

            success += 1
            logger.info(f"Broadcast sent to {uid}")
            await asyncio.sleep(0.3)  # Анти-спам

        except Exception as e:
            logger.error(f"Failed to send to {user_id}: {e}")
            errors += 1

    await message.answer(f"🏁 Рассылка завершена.\n✅ Успешно: {success}\n❌ Ошибок: {errors}")
    await state.clear()


# ==================== ПОЛЬЗОВАТЕЛЬСКАЯ ЧАСТЬ ====================

@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    if db.user_exists(message.from_user.id):
        await message.answer("Ты уже в списке! 👌")
        return

    # Отправляем фото и приветствие
    if INVITE_IMAGE.exists():
        await message.answer_photo(FSInputFile(INVITE_IMAGE))

    await message.answer(MESSAGES["welcome"])
    await asyncio.sleep(1)
    await message.answer(MESSAGES["question_1"])
    await state.set_state(Survey.name)


# --- Обработка ответов ---

# Хендлер для Имени (работает и если State=name, и если просто текст пришел после рассылки)
@dp.message(Survey.name)
async def process_name(message: types.Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer(MESSAGES["question_2"], reply_markup=get_attendance_keyboard())
    await state.set_state(Survey.attendance)


# Чтобы ловить ответ на имя после рассылки, если стейт не установился (хак для надежности)
@dp.message(F.text, State(None))
async def catch_all_start(message: types.Message, state: FSMContext):
    # Если это админ вводит ID - игнорируем
    if message.from_user.id == ADMIN_ID: return
    # Если юзер пишет первое сообщение (имя)
    if not db.user_exists(message.from_user.id):
        await process_name(message, state)


@dp.message(Survey.attendance)
async def process_att(message: types.Message, state: FSMContext):
    await state.update_data(attendance=message.text)
    await message.answer(MESSAGES["question_3"], reply_markup=types.ReplyKeyboardRemove())
    await state.set_state(Survey.alcohol)


@dp.message(Survey.alcohol)
async def process_alc(message: types.Message, state: FSMContext):
    await state.update_data(alcohol=message.text)
    await message.answer(MESSAGES["question_4"], reply_markup=get_companion_keyboard())
    await state.set_state(Survey.companion)


@dp.message(Survey.companion)
async def process_comp(message: types.Message, state: FSMContext):
    await state.update_data(companion=message.text)
    await message.answer(MESSAGES["question_5"], reply_markup=get_challenge_keyboard())
    await state.set_state(Survey.challenge)


@dp.message(Survey.challenge)
async def process_final(message: types.Message, state: FSMContext):
    data = await state.get_data()
    # Сохранение
    await db.save_response(
        user_id=message.from_user.id,
        username=message.from_user.username,
        name=data.get('name'),
        attendance=data.get('attendance'),
        alcohol=data.get('alcohol'),
        companion=data.get('companion'),
        challenge=message.text
    )

    await message.answer(MESSAGES["final"], reply_markup=types.ReplyKeyboardRemove())

    # Уведомление
    await bot.send_message(ADMIN_ID, MESSAGES["admin_notification"].format(
        name=data.get('name'),
        attendance=data.get('attendance'),
        alcohol=data.get('alcohol'),
        companion=data.get('companion'),
        challenge=message.text,
        username=message.from_user.username or "Unknown"
    ))
    await state.clear()


async def main():
    logger.info("Bot started")
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot stopped")