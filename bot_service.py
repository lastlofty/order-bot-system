# bot_service.py - Исправленная версия для службы
import asyncio
import logging
import sys
import os
import json
import signal
import time
from datetime import datetime
from pathlib import Path

# Настройка логирования
log_file = Path(__file__).parent / "bot_service.log"
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file, encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

sys.path.insert(0, str(Path(__file__).parent))

try:
    from aiogram import Bot, Dispatcher, F
    from aiogram.fsm.context import FSMContext
    from aiogram.fsm.storage.memory import MemoryStorage
    from aiogram.filters import CommandStart, StateFilter
    from aiogram.types import Message, CallbackQuery, KeyboardButton
    from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
    from aiogram.client.session.aiohttp import AiohttpSession
    from aiogram.fsm.state import State, StatesGroup
    from dotenv import load_dotenv
    import aiosqlite
except ImportError as e:
    logger.error(f"Ошибка импорта: {e}")
    sys.exit(1)

load_dotenv()

# ===================== КОНФИГУРАЦИЯ =====================

class Config:
    CONFIG_FILE = "bot_config.json"
    CATEGORIES_FILE = "categories.json"
    DATABASE_NAME = "orders.db"
    
    def __init__(self):
        self.config = self.load_config()
        self.categories = self.load_categories()
    
    def load_config(self) -> dict:
        if Path(self.CONFIG_FILE).exists():
            with open(self.CONFIG_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {
            "client_bot_token": os.getenv("CLIENT_BOT_TOKEN", ""),
            "admin_bot_token": os.getenv("ADMIN_BOT_TOKEN", ""),
            "manager_chat_id": os.getenv("MANAGER_CHAT_ID", ""),
            "proxy_url": "http://127.0.0.1:10809",
            "use_proxy": True
        }
    
    def load_categories(self) -> dict:
        if Path(self.CATEGORIES_FILE).exists():
            with open(self.CATEGORIES_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}

config = Config()

# ===================== БАЗА ДАННЫХ =====================

class Database:
    @staticmethod
    async def init_db():
        async with aiosqlite.connect(config.DATABASE_NAME) as db:
            await db.execute('''
                CREATE TABLE IF NOT EXISTS orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    username TEXT,
                    full_name TEXT,
                    category TEXT,
                    subcategory TEXT,
                    brand TEXT,
                    model TEXT,
                    preferences TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    status TEXT DEFAULT 'new'
                )
            ''')
            await db.commit()
    
    @staticmethod
    async def save_order(user_id: int, username: str, full_name: str,
                         category: str, subcategory: str, brand: str = "", 
                         model: str = "", preferences: str = "") -> int:
        async with aiosqlite.connect(config.DATABASE_NAME) as db:
            cursor = await db.execute('''
                INSERT INTO orders (user_id, username, full_name, category, subcategory, brand, model, preferences, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (user_id, username, full_name, category, subcategory, brand, model, preferences, datetime.now()))
            await db.commit()
            return cursor.lastrowid

# ===================== СОСТОЯНИЯ БОТА =====================

class OrderStates(StatesGroup):
    choosing_category = State()
    choosing_subcategory = State()
    choosing_brand = State()
    choosing_model = State()
    entering_preferences = State()
    confirm = State()

# ===================== СЕРВИС БОТА =====================

class TelegramBotService:
    def __init__(self):
        self.client_bot = None
        self.admin_bot = None
        self.dp = None
        self.running = True
        
    def create_keyboard(self, items: list, row_width: int = 2):
        builder = ReplyKeyboardBuilder()
        for item in items:
            builder.add(KeyboardButton(text=str(item)))
        builder.add(KeyboardButton(text="❌ Отменить заказ"))
        builder.add(KeyboardButton(text="🏠 Главное меню"))
        builder.adjust(row_width)
        return builder.as_markup(resize_keyboard=True)
    
    async def setup_handlers(self):
        @self.dp.message(CommandStart())
        @self.dp.message(F.text == "🏠 Главное меню")
        async def cmd_start(message: Message, state: FSMContext):
            await state.clear()
            categories = list(config.categories.keys())
            if categories:
                keyboard = self.create_keyboard(categories, row_width=2)
                await message.answer("👋 Добро пожаловать! Выберите категорию:", reply_markup=keyboard)
            else:
                await message.answer("⚠️ Нет доступных категорий.")
        
        @self.dp.message(F.text == "❌ Отменить заказ")
        async def cancel_order(message: Message, state: FSMContext):
            await state.clear()
            await message.answer("❌ Заказ отменён.")
            await cmd_start(message, state)
        
        @self.dp.message(StateFilter(None), F.text.in_(list(config.categories.keys())))
        async def category_chosen(message: Message, state: FSMContext):
            category = message.text
            await state.update_data(category=category)
            await state.set_state(OrderStates.choosing_subcategory)
            
            subcategories = list(config.categories.get(category, {}).keys())
            if subcategories:
                keyboard = self.create_keyboard(subcategories, row_width=2)
                await message.answer(
                    f"Выбрана категория: <b>{category}</b>\nВыберите подкатегорию:",
                    parse_mode="HTML", reply_markup=keyboard
                )
            else:
                await state.set_state(OrderStates.entering_preferences)
                await message.answer(
                    f"Выбрано: <b>{category}</b>\n\nОпишите пожелания:",
                    parse_mode="HTML", reply_markup=self.create_keyboard(["❌ Отменить заказ"], row_width=1)
                )
        
        @self.dp.message(OrderStates.choosing_subcategory)
        async def subcategory_chosen(message: Message, state: FSMContext):
            data = await state.get_data()
            category = data['category']
            
            if message.text not in config.categories.get(category, {}):
                await message.answer("Пожалуйста, выберите из предложенных вариантов.")
                return
            
            subcategory = message.text
            await state.update_data(subcategory=subcategory)
            subcat_data = config.categories[category][subcategory]
            
            if isinstance(subcat_data, dict):
                await state.set_state(OrderStates.choosing_brand)
                brands = list(subcat_data.keys())
                keyboard = self.create_keyboard(brands, row_width=2)
                await message.answer(
                    f"Выбрано: <b>{category} → {subcategory}</b>\nВыберите бренд:",
                    parse_mode="HTML", reply_markup=keyboard
                )
            elif isinstance(subcat_data, list):
                await state.set_state(OrderStates.choosing_model)
                await state.update_data(brand="")
                keyboard = self.create_keyboard(subcat_data, row_width=2)
                await message.answer(
                    f"Выбрано: <b>{category} → {subcategory}</b>\nВыберите модель:",
                    parse_mode="HTML", reply_markup=keyboard
                )
            else:
                await state.set_state(OrderStates.entering_preferences)
                await state.update_data(brand="", model="")
                await message.answer(
                    f"Выбрано: <b>{category} → {subcategory}</b>\n\nОпишите пожелания:",
                    parse_mode="HTML", reply_markup=self.create_keyboard(["❌ Отменить заказ"], row_width=1)
                )
        
        @self.dp.message(OrderStates.choosing_brand)
        async def brand_chosen(message: Message, state: FSMContext):
            data = await state.get_data()
            category = data['category']
            subcategory = data['subcategory']
            subcat_data = config.categories[category][subcategory]
            
            if message.text not in subcat_data:
                await message.answer("Пожалуйста, выберите из предложенных брендов.")
                return
            
            brand = message.text
            await state.update_data(brand=brand)
            
            models = subcat_data[brand]
            if models:
                await state.set_state(OrderStates.choosing_model)
                keyboard = self.create_keyboard(models, row_width=2)
                await message.answer(
                    f"Выбрано: <b>{category} → {subcategory} → {brand}</b>\nВыберите модель:",
                    parse_mode="HTML", reply_markup=keyboard
                )
            else:
                await state.set_state(OrderStates.entering_preferences)
                await message.answer(
                    f"Выбрано: <b>{category} → {subcategory} → {brand}</b>\n\nОпишите пожелания:",
                    parse_mode="HTML", reply_markup=self.create_keyboard(["❌ Отменить заказ"], row_width=1)
                )
        
        @self.dp.message(OrderStates.choosing_model)
        async def model_chosen(message: Message, state: FSMContext):
            data = await state.get_data()
            await state.update_data(model=message.text)
            await state.set_state(OrderStates.entering_preferences)
            
            path = f"{data['category']} → {data['subcategory']}"
            if data.get('brand'):
                path += f" → {data['brand']}"
            path += f" → {message.text}"
            
            await message.answer(
                f"Выбрано: <b>{path}</b>\n\nОпишите дополнительные пожелания:",
                parse_mode="HTML", reply_markup=self.create_keyboard(["❌ Отменить заказ"], row_width=1)
            )
        
        @self.dp.message(OrderStates.entering_preferences, F.text)
        async def preferences_entered(message: Message, state: FSMContext):
            if message.text == "❌ Отменить заказ":
                await cancel_order(message, state)
                return
            
            preferences = message.text
            await state.update_data(preferences=preferences)
            data = await state.get_data()
            await state.set_state(OrderStates.confirm)
            
            builder = InlineKeyboardBuilder()
            builder.button(text="✅ Подтвердить", callback_data="confirm_order")
            builder.button(text="✏️ Изменить", callback_data="edit_order")
            builder.button(text="❌ Отмена", callback_data="cancel_order")
            builder.adjust(2, 1)
            
            path = f"{data['category']} → {data['subcategory']}"
            if data.get('brand'):
                path += f" → {data['brand']}"
            if data.get('model'):
                path += f" → {data['model']}"
            
            preview = (
                f"📋 <b>Предпросмотр заказа</b>\n\n"
                f"<b>Выбрано:</b>\n{path}\n\n"
                f"<b>Пожелания:</b>\n{preferences[:500]}{'...' if len(preferences) > 500 else ''}\n\n"
                f"Всё верно?"
            )
            await message.answer(preview, parse_mode="HTML", reply_markup=builder.as_markup())
        
        @self.dp.callback_query(OrderStates.confirm, F.data == "confirm_order")
        async def confirm_order(callback: CallbackQuery, state: FSMContext):
            data = await state.get_data()
            user = callback.from_user
            
            order_id = await Database.save_order(
                user_id=user.id,
                username=user.username or "нет",
                full_name=user.full_name,
                category=data['category'],
                subcategory=data['subcategory'],
                brand=data.get('brand', ''),
                model=data.get('model', ''),
                preferences=data['preferences']
            )
            
            path = f"{data['category']} → {data['subcategory']}"
            if data.get('brand'):
                path += f" → {data['brand']}"
            if data.get('model'):
                path += f" → {data['model']}"
            
            if self.admin_bot and config.config.get('manager_chat_id'):
                admin_msg = (
                    f"🆕 <b>НОВЫЙ ЗАКАЗ №{order_id}</b>\n\n"
                    f"👤 Клиент: @{user.username or 'нет'} ({user.full_name})\n"
                    f"🆔 User ID: <code>{user.id}</code>\n"
                    f"📅 Дата: {datetime.now().strftime('%d.%m.%Y %H:%M')}\n\n"
                    f"📌 <b>Выбрано:</b>\n{path}\n\n"
                    f"📝 <b>Пожелания:</b>\n{data['preferences']}"
                )
                try:
                    await self.admin_bot.send_message(int(config.config['manager_chat_id']), admin_msg, parse_mode="HTML")
                    logger.info(f"✅ Заказ №{order_id} отправлен менеджеру")
                except Exception as e:
                    logger.error(f"❌ Ошибка отправки: {e}")
            
            await callback.message.edit_text(f"✅ Заказ №{order_id} создан!", reply_markup=None)
            await state.clear()
            await callback.message.answer("Можете создать новый заказ:", 
                reply_markup=self.create_keyboard(list(config.categories.keys()), row_width=2))
            await callback.answer()
        
        @self.dp.callback_query(OrderStates.confirm, F.data == "edit_order")
        async def edit_order(callback: CallbackQuery, state: FSMContext):
            await state.set_state(OrderStates.entering_preferences)
            await callback.message.edit_text("Введите новые пожелания:", reply_markup=None)
            await callback.message.answer("Ожидаю ввод...", 
                reply_markup=self.create_keyboard(["❌ Отменить заказ"], row_width=1))
            await callback.answer()
        
        @self.dp.callback_query(F.data == "cancel_order")
        async def inline_cancel(callback: CallbackQuery, state: FSMContext):
            await state.clear()
            await callback.message.edit_text("❌ Заказ отменён.")
            await callback.message.answer("Выберите категорию:",
                reply_markup=self.create_keyboard(list(config.categories.keys()), row_width=2))
            await callback.answer()
    
    async def start(self):
        logger.info("🔄 Инициализация базы данных...")
        await Database.init_db()
        
        session = None
        if config.config.get('use_proxy') and config.config.get('proxy_url'):
            try:
                session = AiohttpSession(proxy=config.config['proxy_url'])
                logger.info(f"✅ Прокси: {config.config['proxy_url']}")
            except Exception as e:
                logger.error(f"❌ Ошибка прокси: {e}")
        
        if session:
            self.client_bot = Bot(token=config.config['client_bot_token'], session=session)
            self.admin_bot = Bot(token=config.config['admin_bot_token'], session=session)
        else:
            self.client_bot = Bot(token=config.config['client_bot_token'])
            self.admin_bot = Bot(token=config.config['admin_bot_token'])
        
        me = await self.client_bot.get_me()
        logger.info(f"✅ Клиентский бот: @{me.username}")
        
        self.dp = Dispatcher(storage=MemoryStorage())
        await self.setup_handlers()
        
        logger.info("🚀 Боты запущены!")
        
        try:
            await self.dp.start_polling(self.client_bot)
        except Exception as e:
            logger.error(f"❌ Ошибка поллинга: {e}")
            raise
    
    async def stop(self):
        logger.info("🛑 Остановка...")
        if self.client_bot:
            await self.client_bot.session.close()
        if self.admin_bot:
            await self.admin_bot.session.close()

async def main():
    service = TelegramBotService()
    
    # Настройка обработки сигналов для корректного завершения
    loop = asyncio.get_event_loop()
    
    def signal_handler():
        logger.info("Получен сигнал завершения")
        asyncio.create_task(service.stop())
        loop.stop()
    
    try:
        # Windows не поддерживает add_signal_handler для SIGTERM в некоторых версиях
        signal.signal(signal.SIGINT, lambda s, f: signal_handler())
        signal.signal(signal.SIGTERM, lambda s, f: signal_handler())
    except:
        pass
    
    while True:
        try:
            await service.start()
        except Exception as e:
            logger.error(f"❌ Боты упали: {e}")
            logger.info("🔄 Перезапуск через 10 секунд...")
            await asyncio.sleep(10)

if __name__ == "__main__":
    print("=" * 50)
    print("🤖 Telegram Bot Service v2.0")
    print(f"📁 Рабочая директория: {os.getcwd()}")
    print(f"📝 Лог-файл: {log_file}")
    print("=" * 50)
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Сервис остановлен")
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        logger.error(f"Фатальная ошибка: {e}", exc_info=True)
        sys.exit(1)