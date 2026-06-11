import asyncio
import logging
import sys
from aiogram import Bot, Dispatcher, F, types
from aiogram.fsm.context import FSMContext
from aiogram.filters import CommandStart, StateFilter
from aiogram.types import Message, CallbackQuery
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.exceptions import TelegramNetworkError

from config import CLIENT_BOT_TOKEN, ADMIN_BOT_TOKEN, MANAGER_CHAT_ID
from database import init_db, save_order
from keyboards import get_service_keyboard, get_confirm_keyboard, get_cancel_keyboard
from states import OrderCreation

# Настройка логирования
logging.basicConfig(level=logging.INFO, stream=sys.stdout)

# ----------------- НАСТРОЙКА ПРОКСИ -----------------
# Happ VPN использует HTTP прокси на порту 10809
PROXY_URL = "http://127.0.0.1:10809"

try:
    session = AiohttpSession(proxy=PROXY_URL)
    logging.info(f"✅ Используется прокси: {PROXY_URL}")
    
    client_bot = Bot(token=CLIENT_BOT_TOKEN, session=session)
    admin_bot = Bot(token=ADMIN_BOT_TOKEN, session=session)
except Exception as e:
    logging.error(f"❌ Ошибка настройки прокси: {e}")
    client_bot = Bot(token=CLIENT_BOT_TOKEN)
    admin_bot = Bot(token=ADMIN_BOT_TOKEN)

dp = Dispatcher()

# ----------------- ХЕНДЛЕРЫ -----------------

@dp.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "👋 Добро пожаловать в сервис заказов!\n"
        "Выберите интересующую вас услугу:",
        reply_markup=get_service_keyboard()
    )

@dp.message(F.text == "❌ Отменить заказ")
async def cancel_order(message: Message, state: FSMContext):
    current_state = await state.get_state()
    if current_state is None:
        await message.answer("Нет активного заказа для отмены.", reply_markup=get_service_keyboard())
        return
    await state.clear()
    await message.answer("❌ Заказ отменён.", reply_markup=get_service_keyboard())

@dp.message(StateFilter(None), F.text.in_(["🌐 Создание сайта", "🎨 Дизайн", "📱 SMM продвижение", "📝 Копирайтинг"]))
async def service_chosen(message: Message, state: FSMContext):
    service = message.text
    await state.update_data(service_type=service)
    await state.set_state(OrderCreation.entering_preferences)
    await message.answer(
        f"Вы выбрали: <b>{service}</b>\n\n"
        "Опишите подробно ваши пожелания, требования, бюджет и сроки.\n"
        "Чем подробнее — тем точнее мы сможем оценить задачу.",
        parse_mode="HTML",
        reply_markup=get_cancel_keyboard()
    )

@dp.message(OrderCreation.entering_preferences, F.text)
async def preferences_entered(message: Message, state: FSMContext):
    if message.text == "❌ Отменить заказ":
        await cancel_order(message, state)
        return

    preferences = message.text
    await state.update_data(preferences=preferences)
    data = await state.get_data()
    await state.set_state(OrderCreation.confirm)

    preview = (
        f"📋 <b>Предпросмотр заказа</b>\n\n"
        f"<b>Услуга:</b> {data['service_type']}\n"
        f"<b>Пожелания:</b>\n{preferences[:500]}{'...' if len(preferences) > 500 else ''}\n\n"
        f"Всё верно?"
    )
    await message.answer(preview, parse_mode="HTML", reply_markup=get_confirm_keyboard())

@dp.callback_query(OrderCreation.confirm, F.data == "confirm_order")
async def confirm_order(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    user = callback.from_user

    # Сохраняем заказ в БД
    order_id = await save_order(
        user_id=user.id,
        username=user.username or "нет",
        full_name=user.full_name,
        service_type=data['service_type'],
        preferences=data['preferences']
    )

    # Отправляем уведомление продавцу
    admin_msg = (
        f"🆕 <b>НОВЫЙ ЗАКАЗ №{order_id}</b>\n\n"
        f"👤 Клиент: @{user.username or 'нет'} ({user.full_name})\n"
        f"🆔 User ID: <code>{user.id}</code>\n"
        f"📅 Дата: {callback.message.date.strftime('%d.%m.%Y %H:%M')}\n\n"
        f"📌 <b>Услуга:</b> {data['service_type']}\n"
        f"📝 <b>Пожелания:</b>\n{data['preferences']}"
    )
    try:
        await admin_bot.send_message(MANAGER_CHAT_ID, admin_msg, parse_mode="HTML")
        logging.info(f"✅ Уведомление о заказе #{order_id} отправлено менеджеру")
    except Exception as e:
        logging.error(f"❌ Не удалось отправить уведомление админу: {e}")

    await callback.message.edit_text(
        f"✅ Заказ №{order_id} успешно создан!\n"
        "Мы свяжемся с вами в ближайшее время для уточнения деталей.",
        reply_markup=None
    )
    await state.clear()
    await callback.message.answer(
        "Можете создать новый заказ или просто ждать ответа.",
        reply_markup=get_service_keyboard()
    )
    await callback.answer()

@dp.callback_query(OrderCreation.confirm, F.data == "edit_order")
async def edit_order(callback: CallbackQuery, state: FSMContext):
    await state.set_state(OrderCreation.entering_preferences)
    await callback.message.edit_text(
        "Введите новые пожелания:",
        reply_markup=None
    )
    await callback.message.answer("Ожидаю ввод...", reply_markup=get_cancel_keyboard())
    await callback.answer()

@dp.callback_query(F.data == "cancel_order")
async def inline_cancel(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("❌ Заказ отменён.")
    await callback.message.answer("Выберите услугу:", reply_markup=get_service_keyboard())
    await callback.answer()

# ----------------- ЗАПУСК -----------------

async def main():
    await init_db()
    logging.info("🚀 Клиентский бот запускается...")
    try:
        await dp.start_polling(client_bot)
    except TelegramNetworkError as e:
        logging.critical(f"❌ Нет соединения с Telegram API. Проверьте что Happ VPN запущен. Ошибка: {e}")
    except Exception as e:
        logging.critical(f"❌ Критическая ошибка: {e}")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Бот остановлен")