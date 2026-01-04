import asyncio
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import FSInputFile

from config import BOT_TOKEN, ADMIN_ID, INVITE_IMAGE, MESSAGES, BTN_BACK
from database import Database
from utils import (setup_logger, get_admin_keyboard, get_attendance_keyboard,
                   get_companion_keyboard, get_challenge_keyboard, get_back_only_keyboard)

logger = setup_logger()
bot = Bot(token=BOT_TOKEN, parse_mode="HTML")
dp = Dispatcher(storage=MemoryStorage())
db = Database()


class Survey(StatesGroup):
    name = State()
    attendance = State()
    alcohol = State()
    companion = State()
    challenge = State()


class AdminState(StatesGroup):
    waiting_for_ids = State()
    waiting_for_delete_id = State()


# ==================== ЛОГИКА "НАЗАД" ====================
@dp.message(F.text == BTN_BACK)
async def go_back(message: types.Message, state: FSMContext):
    current_state = await state.get_state()

    if current_state == Survey.attendance.state:
        await message.answer(MESSAGES["question_1"], reply_markup=types.ReplyKeyboardRemove())
        await state.set_state(Survey.name)

    elif current_state == Survey.alcohol.state:
        await message.answer(MESSAGES["question_2"], reply_markup=get_attendance_keyboard())
        await state.set_state(Survey.attendance)

    elif current_state == Survey.companion.state:
        await message.answer(MESSAGES["question_3"], reply_markup=get_back_only_keyboard())
        await state.set_state(Survey.alcohol)

    elif current_state == Survey.challenge.state:
        await message.answer(MESSAGES["question_4"], reply_markup=get_companion_keyboard())
        await state.set_state(Survey.companion)

    logger.info(f"User {message.from_user.id} clicked Back at {current_state}")


# ==================== АДМИН КОМАНДЫ ====================
@dp.message(Command("admin"))
async def admin_panel(message: types.Message):
    if message.from_user.id != ADMIN_ID: return
    await message.answer("🛠 Админ-панель:", reply_markup=get_admin_keyboard())


@dp.message(Command("delete"))
async def cmd_delete(message: types.Message):
    if message.from_user.id != ADMIN_ID: return
    args = message.text.split()
    if len(args) < 2:
        return await message.answer("Используй: /delete ID_ПОЛЬЗОВАТЕЛЯ")

    uid = args[1]
    if db.delete_user(int(uid)):
        await message.answer(f"✅ Юзер {uid} удален. Он может пройти опрос заново.")
        logger.info(f"Admin deleted user {uid}")
    else:
        await message.answer("❌ Юзер не найден в базе.")


@dp.callback_query(F.data == "admin_delete_user")
async def ask_delete_id(call: types.CallbackQuery, state: FSMContext):
    await call.message.answer("Пришли ID пользователя для удаления:")
    await state.set_state(AdminState.waiting_for_delete_id)
    await call.answer()


@dp.message(AdminState.waiting_for_delete_id)
async def process_admin_delete(message: types.Message, state: FSMContext):
    if not message.text.isdigit():
        return await message.answer("ID должен быть числом.")

    if db.delete_user(int(message.text)):
        await message.answer(f"✅ Пользователь {message.text} удален.")
    else:
        await message.answer("❌ Не найден.")
    await state.clear()


@dp.callback_query(F.data == "export_csv")
async def export_data(call: types.CallbackQuery):
    path = db.export_to_csv()
    await call.message.answer_document(FSInputFile(path))
    await call.answer()


@dp.callback_query(F.data == "start_broadcast")
async def start_broadcast(call: types.CallbackQuery, state: FSMContext):
    await call.message.answer("Пришли список ID через пробел:")
    await state.set_state(AdminState.waiting_for_ids)
    await call.answer()


@dp.message(AdminState.waiting_for_ids)
async def process_broadcast(message: types.Message, state: FSMContext):
    ids = [i.strip() for i in message.text.replace('\n', ' ').split() if i.strip().isdigit()]
    await message.answer(f"🚀 Рассылка на {len(ids)} чел...")
    for uid in ids:
        try:
            if INVITE_IMAGE.exists(): await bot.send_photo(uid, FSInputFile(INVITE_IMAGE))
            await bot.send_message(uid, MESSAGES["welcome"])
            await asyncio.sleep(0.5)
            await bot.send_message(uid, MESSAGES["question_1"])
        except Exception:
            pass
    await message.answer("🏁 Готово.")
    await state.clear()


# ==================== ОПРОС ====================
@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    await state.clear()  # Полный сброс при старте
    if db.user_exists(message.from_user.id):
        return await message.answer("Ты уже в списке! 👌 Хочешь изменить ответы? Напиши админу.")

    if INVITE_IMAGE.exists():
        await message.answer_photo(FSInputFile(INVITE_IMAGE))

    await message.answer(MESSAGES["welcome"])
    await asyncio.sleep(1)
    await message.answer(MESSAGES["question_1"], reply_markup=types.ReplyKeyboardRemove())
    await state.set_state(Survey.name)


@dp.message(Survey.name)
async def sub_name(message: types.Message, state: FSMContext):
    if message.text == BTN_BACK: return  # Игнорим на 1 шаге
    await state.update_data(name=message.text)
    await message.answer(MESSAGES["question_2"], reply_markup=get_attendance_keyboard())
    await state.set_state(Survey.attendance)


@dp.message(Survey.attendance)
async def sub_att(message: types.Message, state: FSMContext):
    await state.update_data(attendance=message.text)
    await message.answer(MESSAGES["question_3"], reply_markup=get_back_only_keyboard())
    await state.set_state(Survey.alcohol)


@dp.message(Survey.alcohol)
async def sub_alc(message: types.Message, state: FSMContext):
    await state.update_data(alcohol=message.text)
    await message.answer(MESSAGES["question_4"], reply_markup=get_companion_keyboard())
    await state.set_state(Survey.companion)


@dp.message(Survey.companion)
async def sub_comp(message: types.Message, state: FSMContext):
    await state.update_data(companion=message.text)
    await message.answer(MESSAGES["question_5"], reply_markup=get_challenge_keyboard())
    await state.set_state(Survey.challenge)


@dp.message(Survey.challenge)
async def sub_final(message: types.Message, state: FSMContext):
    data = await state.get_data()
    await db.save_response(message.from_user.id, message.from_user.username,
                           data['name'], data['attendance'], data['alcohol'],
                           data['companion'], message.text)

    await message.answer(MESSAGES["final"], reply_markup=types.ReplyKeyboardRemove())

    await bot.send_message(ADMIN_ID, MESSAGES["admin_notification"].format(
        name=data['name'], attendance=data['attendance'], alcohol=data['alcohol'],
        companion=data['companion'], challenge=message.text,
        username=message.from_user.username or "нет", user_id=message.from_user.id
    ))
    await state.clear()


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())