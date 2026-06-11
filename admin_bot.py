import asyncio
import logging
import sys
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.exceptions import TelegramNetworkError

from config import ADMIN_BOT_TOKEN, MANAGER_CHAT_ID, DATABASE_NAME
import aiosqlite

logging.basicConfig(level=logging.INFO, stream=sys.stdout)

# ----------------- НАСТРОЙКА ПРОКСИ -----------------
PROXY_URL = "http://127.0.0.1:10809"

try:
    session = AiohttpSession(proxy=PROXY_URL)
    logging.info(f"✅ Используется прокси: {PROXY_URL}")
    admin_bot = Bot(token=ADMIN_BOT_TOKEN, session=session)
except Exception as e:
    logging.error(f"❌ Ошибка настройки прокси: {e}")
    admin_bot = Bot(token=ADMIN_BOT_TOKEN)

dp = Dispatcher()

def is_manager_chat(message: Message) -> bool:
    return message.chat.id == MANAGER_CHAT_ID

@dp.message(Command("start"))
async def cmd_start(message: Message):
    if not is_manager_chat(message):
        await message.answer("Этот бот предназначен только для менеджера.")
        return
    await message.answer(
        "👨‍💼 Бот для уведомлений о заказах.\n\n"
        "Доступные команды:\n"
        "/orders - показать последние 5 заказов"
    )

@dp.message(Command("orders"))
async def show_orders(message: Message):
    if not is_manager_chat(message):
        await message.answer("Доступ запрещён.")
        return

    async with aiosqlite.connect(DATABASE_NAME) as db:
        async with db.execute(
            "SELECT id, full_name, username, service_type, created_at, status "
            "FROM orders ORDER BY created_at DESC LIMIT 5"
        ) as cursor:
            orders = await cursor.fetchall()

    if not orders:
        await message.answer("Заказов пока нет.")
        return

    text = "📋 <b>Последние заказы:</b>\n\n"
    for o in orders:
        text += (
            f"🆔 <b>Заказ #{o[0]}</b>\n"
            f"👤 {o[1]} (@{o[2]})\n"
            f"📌 {o[3]}\n"
            f"🕒 {o[4][:16]}\n"
            f"Статус: {o[5]}\n"
            f"----------------\n"
        )
    await message.answer(text, parse_mode="HTML")

async def main():
    logging.info("🚀 Админский бот запускается...")
    try:
        await dp.start_polling(admin_bot)
    except TelegramNetworkError as e:
        logging.critical(f"❌ Нет соединения с Telegram API. Проверьте что Happ VPN запущен. Ошибка: {e}")
    except Exception as e:
        logging.critical(f"❌ Критическая ошибка: {e}")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Бот остановлен")