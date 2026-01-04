import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import FSInputFile

from config import BOT_TOKEN, ADMIN_ID, INVITE_IMAGE, MESSAGES, BTN_BACK, BTN_CANCEL
from database import Database
from utils import (get_admin_keyboard, get_attendance_keyboard,
                   get_companion_keyboard, get_challenge_keyboard, get_back_cancel_keyboard)

# Логирование
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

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
    waiting_for_invite_ids = State()  # Для приглашений (картинка + старт)
    waiting_for_delete_id = State()  # Для удаления
    waiting_for_announcement = State()  # Для рассылки всем

    # Новые состояния для рассылки сообщения по списку
    waiting_for_target_ids = State()
    waiting_for_target_message = State()


# ==================== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ====================

def parse_ids(text):
    """Парсит ID из текста, заменяя запятые и переносы"""
    clean_text = text.replace(',', ' ').replace('\n', ' ')
    return [x.strip() for x in clean_text.split() if x.strip().isdigit()]


# ==================== КНОПКИ УПРАВЛЕНИЯ (ЮЗЕР) ====================

@dp.message(F.text == BTN_CANCEL)
async def cancel_handler(message: types.Message, state: FSMContext):
    await state.clear()
    await cmd_start(message, state)


@dp.message(F.text == BTN_BACK)
async def back_handler(message: types.Message, state: FSMContext):
    curr = await state.get_state()
    if curr == Survey.attendance.state:
        await message.answer(MESSAGES["question_1"], reply_markup=types.ReplyKeyboardRemove())
        await state.set_state(Survey.name)
    elif curr == Survey.alcohol.state:
        await message.answer(MESSAGES["question_2"], reply_markup=get_attendance_keyboard())
        await state.set_state(Survey.attendance)
    elif curr == Survey.companion.state:
        await message.answer(MESSAGES["question_3"], reply_markup=get_back_cancel_keyboard())
        await state.set_state(Survey.alcohol)
    elif curr == Survey.challenge.state:
        await message.answer(MESSAGES["question_4"], reply_markup=get_companion_keyboard())
        await state.set_state(Survey.companion)


# ==================== АДМИНКА: РАССЫЛКА СООБЩЕНИЯ СПИСКУ (НОВОЕ) ====================

@dp.callback_query(F.data == "start_target_mail")
async def target_mail_start(call: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.answer(
        "📝 <b>Шаг 1/2:</b> Пришли список ID пользователей (через пробел), которым нужно отправить сообщение.")
    await state.set_state(AdminState.waiting_for_target_ids)
    await call.answer()


@dp.message(AdminState.waiting_for_target_ids)
async def target_mail_ids(message: types.Message, state: FSMContext):
    ids = parse_ids(message.text)
    if not ids:
        return await message.answer("❌ Не нашел ID. Попробуй еще раз.")

    await state.update_data(target_ids=ids)
    await message.answer(
        f"✅ Найдено {len(ids)} получателей.\n\n📝 <b>Шаг 2/2:</b> Теперь пришли текст сообщения (можно с фото, но лучше текстом).")
    await state.set_state(AdminState.waiting_for_target_message)


@dp.message(AdminState.waiting_for_target_message)
async def target_mail_send(message: types.Message, state: FSMContext):
    data = await state.get_data()
    ids = data.get('target_ids', [])

    msg_text = message.text
    success = 0
    failed = []

    await message.answer("🚀 Отправляю...")

    for uid in ids:
        try:
            await bot.send_message(int(uid), msg_text)
            success += 1
            await asyncio.sleep(0.05)
        except Exception as e:
            failed.append(uid)
            logger.error(f"Target mail error for {uid}: {e}")

    report = f"🏁 <b>Рассылка завершена</b>\n✅ Успешно: {success}\n❌ Ошибок: {len(failed)}"
    if failed:
        report += f"\n\nНе удалось отправить ID: {', '.join(failed)}\n(Скорее всего, они заблокировали бота или не нажимали Start)"

    await message.answer(report)
    await state.clear()


# ==================== АДМИНКА: ПРИГЛАШЕНИЕ ПО ID ====================

@dp.callback_query(F.data == "start_invite_broadcast")
async def invite_start(call: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.answer(
        "💌 <b>Рассылка приглашений</b>\nПришли список ID (через пробел) тех, кому отправить приглашение и начать опрос.")
    await state.set_state(AdminState.waiting_for_invite_ids)
    await call.answer()


@dp.message(AdminState.waiting_for_invite_ids)
async def invite_process(message: types.Message, state: FSMContext):
    ids = parse_ids(message.text)
    if not ids:
        return await message.answer("❌ ID не найдены.")

    await message.answer(f"🚀 Рассылаю приглашения на {len(ids)} ID...")

    success = 0
    failed = []

    for uid in ids:
        try:
            if INVITE_IMAGE.exists():
                await bot.send_photo(uid, FSInputFile(INVITE_IMAGE))
            await bot.send_message(uid, MESSAGES["welcome"])
            await bot.send_message(uid, MESSAGES["question_1"])
            success += 1
            await asyncio.sleep(0.1)
        except Exception as e:
            failed.append(uid)
            logger.error(f"Invite error for {uid}: {e}")

    report = f"🏁 <b>Приглашения отправлены</b>\n✅ Успешно: {success}\n❌ Не дошло: {len(failed)}"
    if failed:
        report += f"\nID ошибок: {', '.join(failed)}\n(Причина: юзер не запускал бота)"

    await message.answer(report)
    await state.clear()


# ==================== АДМИНКА: УДАЛЕНИЕ И ОБЪЯВЛЕНИЕ ВСЕМ ====================

@dp.callback_query(F.data == "admin_delete_user")
async def delete_start(call: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.answer(
        "🗑 Пришли ID пользователя, которого нужно удалить из базы (чтобы он мог пройти опрос заново).")
    await state.set_state(AdminState.waiting_for_delete_id)
    await call.answer()


@dp.message(AdminState.waiting_for_delete_id)
async def delete_process(message: types.Message, state: FSMContext):
    clean_text = message.text.strip()
    if not clean_text.isdigit():
        return await message.answer("❌ ID должен быть числом.")

    uid = int(clean_text)
    if db.delete_user(uid):
        await message.answer(f"✅ Пользователь {uid} успешно удален из базы.")
    else:
        await message.answer(f"⚠️ Пользователь {uid} не найден в базе данных.")
    await state.clear()


@dp.callback_query(F.data == "broadcast_announcement")
async def announce_start(call: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.answer(
        "📢 <b>Объявление ВСЕМ</b>\nПришли текст, который получат ВСЕ зарегистрированные в базе гости.")
    await state.set_state(AdminState.waiting_for_announcement)
    await call.answer()


@dp.message(AdminState.waiting_for_announcement)
async def announce_process(message: types.Message, state: FSMContext):
    uids = db.get_all_user_ids()
    if not uids:
        await message.answer("База пуста, некому писать.")
        await state.clear()
        return

    await message.answer(f"📢 Рассылаю на {len(uids)} человек...")
    count = 0
    for uid in uids:
        try:
            await bot.send_message(uid, f"🔔 <b>ОБЪЯВЛЕНИЕ:</b>\n\n{message.text}")
            count += 1
            await asyncio.sleep(0.05)
        except:
            pass

    await message.answer(f"✅ Доставлено {count} из {len(uids)}.")
    await state.clear()


# ==================== ОБЩИЕ КОМАНДЫ АДМИНА ====================

@dp.message(Command("admin"))
async def admin_panel(message: types.Message):
    if message.from_user.id != ADMIN_ID: return
    await message.answer("🛠 Панель управления:", reply_markup=get_admin_keyboard())


@dp.callback_query(F.data == "export_csv")
async def export(call: types.CallbackQuery):
    try:
        path = db.export_to_csv()
        await call.message.answer_document(FSInputFile(path))
    except Exception as e:
        await call.message.answer(f"Ошибка экспорта: {e}")
    await call.answer()


@dp.callback_query(F.data == "show_stats")
async def stats(call: types.CallbackQuery):
    res = db.get_all_responses()
    await call.message.answer(f"📊 Всего ответов в базе: {len(res)}")
    await call.answer()


# ==================== ОПРОС ПОЛЬЗОВАТЕЛЕЙ ====================

@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    await state.clear()

    # Если юзер уже есть в базе — даем знать, но позволяем перепройти через кнопку Restart
    if db.user_exists(message.from_user.id):
        # Можно раскомментировать, если хотим запретить повторный старт без удаления
        # return await message.answer("Ты уже в списке. Если хочешь заполнить заново — нажми '🔄 Начать заново'.")
        pass

    if INVITE_IMAGE.exists():
        await message.answer_photo(FSInputFile(INVITE_IMAGE))

    await message.answer(MESSAGES["welcome"])
    await asyncio.sleep(0.5)
    await message.answer(MESSAGES["question_1"], reply_markup=types.ReplyKeyboardRemove())
    await state.set_state(Survey.name)


@dp.message(Survey.name)
async def p_name(message: types.Message, state: FSMContext):
    if message.text in [BTN_BACK, BTN_CANCEL]: return
    await state.update_data(name=message.text)
    await message.answer(MESSAGES["question_2"], reply_markup=get_attendance_keyboard())
    await state.set_state(Survey.attendance)


@dp.message(Survey.attendance)
async def p_att(message: types.Message, state: FSMContext):
    await state.update_data(attendance=message.text)
    await message.answer(MESSAGES["question_3"], reply_markup=get_back_cancel_keyboard())
    await state.set_state(Survey.alcohol)


@dp.message(Survey.alcohol)
async def p_alc(message: types.Message, state: FSMContext):
    await state.update_data(alcohol=message.text)
    await message.answer(MESSAGES["question_4"], reply_markup=get_companion_keyboard())
    await state.set_state(Survey.companion)


@dp.message(Survey.companion)
async def p_comp(message: types.Message, state: FSMContext):
    await state.update_data(companion=message.text)
    await message.answer(MESSAGES["question_5"], reply_markup=get_challenge_keyboard())
    await state.set_state(Survey.challenge)


@dp.message(Survey.challenge)
async def p_final(message: types.Message, state: FSMContext):
    data = await state.get_data()
    # Сохраняем в БД (автоматически удаляет старую запись этого юзера)
    await db.save_response(message.from_user.id, message.from_user.username,
                           data['name'], data['attendance'], data['alcohol'],
                           data['companion'], message.text)

    await message.answer(MESSAGES["final"], reply_markup=types.ReplyKeyboardRemove())

    # Уведомление админу
    try:
        await bot.send_message(ADMIN_ID, MESSAGES["admin_notification"].format(
            name=data['name'], attendance=data['attendance'], alcohol=data['alcohol'],
            companion=data['companion'], challenge=message.text,
            username=message.from_user.username or "нет", user_id=message.from_user.id
        ))
    except Exception as e:
        logger.error(f"Не удалось отправить уведомление админу: {e}")

    await state.clear()


async def main():
    print("\n" + "=" * 30)
    print("🚀 БОТ ЗАПУЩЕН. ОШИБКИ ИСПРАВЛЕНЫ.")
    print(f"Админ ID: {ADMIN_ID}")
    print("=" * 30 + "\n")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())