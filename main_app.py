import sys
import json
import asyncio
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QTextEdit, QTreeWidget, QTreeWidgetItem,
    QTabWidget, QLineEdit, QMessageBox, QSplitter, QGroupBox,
    QCheckBox, QDialog, QFormLayout, QDialogButtonBox,
    QMenu, QAction, QHeaderView, QInputDialog, QComboBox
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QThread
from PyQt5.QtGui import QFont, QPalette, QColor, QTextCharFormat, QBrush

from aiogram import Bot, Dispatcher, types, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.filters import CommandStart, StateFilter
from aiogram.types import Message, CallbackQuery, ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.fsm.state import State, StatesGroup
from dotenv import load_dotenv

import aiosqlite

# Загрузка переменных окружения
load_dotenv()

# ===================== КОНФИГУРАЦИЯ =====================

class Config:
    """Управление конфигурацией приложения"""
    
    CONFIG_FILE = "bot_config.json"
    CATEGORIES_FILE = "categories.json"
    DATABASE_NAME = "orders.db"
    
    def __init__(self):
        self.config = self.load_config()
        self.categories = self.load_categories()
    
    def load_config(self) -> dict:
        """Загрузка конфигурации ботов"""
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
    
    def save_config(self):
        """Сохранение конфигурации"""
        with open(self.CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(self.config, f, indent=4, ensure_ascii=False)
    
    def load_categories(self) -> dict:
        """Загрузка категорий товаров/услуг (поддержка многоуровневости)"""
        if Path(self.CATEGORIES_FILE).exists():
            with open(self.CATEGORIES_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        
        # Многоуровневые категории по умолчанию
        default_categories = {
            "👟 Обувь": {
                "Nike": ["Air Max", "Air Force 1", "Jordan", "Blazer", "Dunk"],
                "Adidas": ["Superstar", "Stan Smith", "Ultraboost", "NMD", "Yeezy"],
                "Puma": ["Suede", "RS-X", "Cali", "Future Rider"],
                "Reebok": ["Classic Leather", "Club C", "Pump", "Nano"],
                "New Balance": ["574", "990", "327", "550"]
            },
            "👕 Одежда": {
                "Футболки": ["Базовые", "Принтованные", "Поло", "Лонгсливы"],
                "Джинсы": ["Skinny", "Slim", "Straight", "Relaxed", "Wide"],
                "Куртки": ["Кожаные", "Джинсовые", "Пуховики", "Бомберы", "Ветровки"],
                "Платья": ["Вечерние", "Повседневные", "Летние", "Коктейльные"]
            },
            "⌚ Аксессуары": {
                "Часы": ["Casio", "Apple Watch", "Samsung", "Xiaomi", "G-Shock"],
                "Сумки": ["Рюкзаки", "Клатчи", "Шопперы", "Поясные"],
                "Очки": ["Солнцезащитные", "Для зрения", "Спортивные"]
            },
            "💻 Электроника": {
                "Смартфоны": ["iPhone", "Samsung", "Xiaomi", "Nothing", "Google Pixel"],
                "Ноутбуки": ["MacBook", "Dell", "HP", "Lenovo", "ASUS"],
                "Планшеты": ["iPad", "Samsung Tab", "Xiaomi Pad", "Huawei"]
            },
            "🛠 Услуги": {
                "🌐 Создание сайта": ["Лендинг", "Интернет-магазин", "Корпоративный", "Визитка"],
                "🎨 Дизайн": ["Логотип", "Фирменный стиль", "Упаковка", "Соцсети"],
                "📱 SMM продвижение": ["Instagram", "Telegram", "VK", "Яндекс.Дзен"],
                "📝 Копирайтинг": ["Статьи", "Посты", "SEO-тексты", "Реклама"]
            }
        }
        
        with open(self.CATEGORIES_FILE, 'w', encoding='utf-8') as f:
            json.dump(default_categories, f, indent=4, ensure_ascii=False)
        
        return default_categories
    
    def save_categories(self):
        """Сохранение категорий"""
        with open(self.CATEGORIES_FILE, 'w', encoding='utf-8') as f:
            json.dump(self.categories, f, indent=4, ensure_ascii=False)

config = Config()

# ===================== БАЗА ДАННЫХ =====================

class Database:
    """Управление базой данных"""
    
    @staticmethod
    async def init_db():
        """Инициализация базы данных"""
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
        """Сохранение заказа"""
        async with aiosqlite.connect(config.DATABASE_NAME) as db:
            cursor = await db.execute('''
                INSERT INTO orders (user_id, username, full_name, category, subcategory, brand, model, preferences, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (user_id, username, full_name, category, subcategory, brand, model, preferences, datetime.now()))
            await db.commit()
            return cursor.lastrowid
    
    @staticmethod
    async def get_orders(limit: int = 100) -> List:
        """Получение списка заказов"""
        async with aiosqlite.connect(config.DATABASE_NAME) as db:
            async with db.execute(
                "SELECT * FROM orders ORDER BY created_at DESC LIMIT ?", 
                (limit,)
            ) as cursor:
                return await cursor.fetchall()
    
    @staticmethod
    async def update_order_status(order_id: int, status: str):
        """Обновление статуса заказа"""
        async with aiosqlite.connect(config.DATABASE_NAME) as db:
            await db.execute(
                "UPDATE orders SET status = ? WHERE id = ?",
                (status, order_id)
            )
            await db.commit()

# ===================== СОСТОЯНИЯ БОТА =====================

class OrderStates(StatesGroup):
    """Состояния для FSM"""
    choosing_category = State()
    choosing_subcategory = State()
    choosing_brand = State()
    choosing_model = State()
    entering_preferences = State()
    confirm = State()

# ===================== ЛОГГЕР ДЛЯ ИНТЕРФЕЙСА =====================

class QtHandler(logging.Handler):
    """Обработчик логов для отображения в Qt"""
    
    def __init__(self, signal):
        super().__init__()
        self.signal = signal
        self.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s', 
                                           datefmt='%H:%M:%S'))
    
    def emit(self, record):
        msg = self.format(record)
        self.signal.emit(msg)

# ===================== ПОТОК ДЛЯ БОТОВ =====================

class BotThread(QThread):
    """Поток для запуска ботов"""
    
    log_signal = pyqtSignal(str)
    status_signal = pyqtSignal(str, bool)
    
    def __init__(self):
        super().__init__()
        self.client_bot = None
        self.admin_bot = None
        self.dp = None
        self.running = False
        self.loop = None
        
        # Настройка логгера
        self.logger = logging.getLogger('BotThread')
        self.logger.setLevel(logging.INFO)
        self.logger.addHandler(QtHandler(self.log_signal))
    
    def create_keyboard(self, items: List[str], row_width: int = 2) -> ReplyKeyboardMarkup:
        """Создание клавиатуры из списка элементов"""
        builder = ReplyKeyboardBuilder()
        for item in items:
            builder.add(KeyboardButton(text=item))
        builder.add(KeyboardButton(text="❌ Отменить заказ"))
        builder.add(KeyboardButton(text="🏠 Главное меню"))
        builder.adjust(row_width)
        return builder.as_markup(resize_keyboard=True)
    
    async def setup_handlers(self):
        """Настройка обработчиков бота"""
        
        @self.dp.message(CommandStart())
        @self.dp.message(F.text == "🏠 Главное меню")
        async def cmd_start(message: Message, state: FSMContext):
            await state.clear()
            categories = list(config.categories.keys())
            if categories:
                keyboard = self.create_keyboard(categories, row_width=2)
                await message.answer(
                    "👋 Добро пожаловать! Выберите категорию:",
                    reply_markup=keyboard
                )
            else:
                await message.answer("⚠️ Нет доступных категорий. Обратитесь к администратору.")
        
        @self.dp.message(F.text == "❌ Отменить заказ")
        async def cancel_order(message: Message, state: FSMContext):
            current_state = await state.get_state()
            if current_state is None:
                await cmd_start(message, state)
                return
            await state.clear()
            await message.answer("❌ Заказ отменён.")
            await cmd_start(message, state)
        
        @self.dp.message(StateFilter(None), F.text.in_(list(config.categories.keys())))
        async def category_chosen(message: Message, state: FSMContext):
            category = message.text
            await state.update_data(category=category)
            await state.set_state(OrderStates.choosing_subcategory)
            
            subcategories = list(config.categories.get(category, {}).keys())
            keyboard = self.create_keyboard(subcategories, row_width=2)
            await message.answer(
                f"Выбрана категория: <b>{category}</b>\nВыберите подкатегорию:",
                parse_mode="HTML",
                reply_markup=keyboard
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
            
            # Проверяем, есть ли бренды/модели
            subcat_data = config.categories[category][subcategory]
            
            if isinstance(subcat_data, dict):
                # Есть бренды
                await state.set_state(OrderStates.choosing_brand)
                brands = list(subcat_data.keys())
                keyboard = self.create_keyboard(brands, row_width=2)
                await message.answer(
                    f"Выбрано: <b>{category} → {subcategory}</b>\nВыберите бренд:",
                    parse_mode="HTML",
                    reply_markup=keyboard
                )
            elif isinstance(subcat_data, list):
                # Сразу модели
                await state.set_state(OrderStates.choosing_model)
                await state.update_data(brand="")
                keyboard = self.create_keyboard(subcat_data, row_width=2)
                await message.answer(
                    f"Выбрано: <b>{category} → {subcategory}</b>\nВыберите модель:",
                    parse_mode="HTML",
                    reply_markup=keyboard
                )
            else:
                # Нет подуровней
                await state.set_state(OrderStates.entering_preferences)
                await state.update_data(brand="", model="")
                await message.answer(
                    f"Выбрано: <b>{category} → {subcategory}</b>\n\n"
                    "Опишите подробно ваши пожелания:",
                    parse_mode="HTML",
                    reply_markup=self.create_keyboard(["❌ Отменить заказ"], row_width=1)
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
            await state.set_state(OrderStates.choosing_model)
            
            models = subcat_data[brand]
            keyboard = self.create_keyboard(models, row_width=2)
            await message.answer(
                f"Выбрано: <b>{category} → {subcategory} → {brand}</b>\nВыберите модель:",
                parse_mode="HTML",
                reply_markup=keyboard
            )
        
        @self.dp.message(OrderStates.choosing_model)
        async def model_chosen(message: Message, state: FSMContext):
            data = await state.get_data()
            category = data['category']
            subcategory = data['subcategory']
            brand = data.get('brand', '')
            
            model = message.text
            await state.update_data(model=model)
            await state.set_state(OrderStates.entering_preferences)
            
            path = f"{category} → {subcategory}"
            if brand:
                path += f" → {brand}"
            path += f" → {model}"
            
            await message.answer(
                f"Выбрано: <b>{path}</b>\n\n"
                "Опишите дополнительные пожелания (размер, цвет, количество и т.д.):",
                parse_mode="HTML",
                reply_markup=self.create_keyboard(["❌ Отменить заказ"], row_width=1)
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
            
            # Создание клавиатуры подтверждения
            builder = InlineKeyboardBuilder()
            builder.button(text="✅ Подтвердить", callback_data="confirm_order")
            builder.button(text="✏️ Изменить", callback_data="edit_order")
            builder.button(text="❌ Отмена", callback_data="cancel_order")
            builder.adjust(2, 1)
            
            # Формируем путь заказа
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
            
            # Сохранение заказа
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
            
            # Формируем путь для уведомления
            path = f"{data['category']} → {data['subcategory']}"
            if data.get('brand'):
                path += f" → {data['brand']}"
            if data.get('model'):
                path += f" → {data['model']}"
            
            # Отправка уведомления менеджеру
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
                    await self.admin_bot.send_message(
                        int(config.config['manager_chat_id']), 
                        admin_msg, 
                        parse_mode="HTML"
                    )
                    self.logger.info(f"✅ Уведомление о заказе #{order_id} отправлено менеджеру")
                except Exception as e:
                    self.logger.error(f"❌ Ошибка отправки уведомления: {e}")
            
            await callback.message.edit_text(
                f"✅ Заказ №{order_id} успешно создан!\n"
                "Мы свяжемся с вами в ближайшее время.",
                reply_markup=None
            )
            await state.clear()
            await callback.message.answer(
                "Можете создать новый заказ:",
                reply_markup=self.create_keyboard(list(config.categories.keys()), row_width=2)
            )
            await callback.answer()
        
        @self.dp.callback_query(OrderStates.confirm, F.data == "edit_order")
        async def edit_order(callback: CallbackQuery, state: FSMContext):
            await state.set_state(OrderStates.entering_preferences)
            await callback.message.edit_text("Введите новые пожелания:", reply_markup=None)
            await callback.message.answer(
                "Ожидаю ввод...",
                reply_markup=self.create_keyboard(["❌ Отменить заказ"], row_width=1)
            )
            await callback.answer()
        
        @self.dp.callback_query(F.data == "cancel_order")
        async def inline_cancel(callback: CallbackQuery, state: FSMContext):
            await state.clear()
            await callback.message.edit_text("❌ Заказ отменён.")
            await callback.message.answer(
                "Выберите категорию:",
                reply_markup=self.create_keyboard(list(config.categories.keys()), row_width=2)
            )
            await callback.answer()
    
    async def run_bots(self):
        """Запуск ботов"""
        try:
            # Инициализация базы данных
            await Database.init_db()
            
            # Настройка сессии с прокси
            session = None
            if config.config.get('use_proxy') and config.config.get('proxy_url'):
                try:
                    session = AiohttpSession(proxy=config.config['proxy_url'])
                    self.logger.info(f"✅ Используется прокси: {config.config['proxy_url']}")
                except Exception as e:
                    self.logger.error(f"❌ Ошибка настройки прокси: {e}")
            
            # Инициализация ботов
            if session:
                self.client_bot = Bot(token=config.config['client_bot_token'], session=session)
                self.admin_bot = Bot(token=config.config['admin_bot_token'], session=session)
            else:
                self.client_bot = Bot(token=config.config['client_bot_token'])
                self.admin_bot = Bot(token=config.config['admin_bot_token'])
            
            # Инициализация диспетчера
            self.dp = Dispatcher(storage=MemoryStorage())
            await self.setup_handlers()
            
            self.logger.info("🚀 Боты запущены!")
            self.status_signal.emit("client", True)
            self.status_signal.emit("admin", True)
            
            # Запуск поллинга
            await self.dp.start_polling(self.client_bot)
            
        except Exception as e:
            self.logger.error(f"❌ Критическая ошибка: {e}")
            self.status_signal.emit("client", False)
            self.status_signal.emit("admin", False)
    
    def run(self):
        """Запуск потока"""
        self.running = True
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        
        try:
            self.loop.run_until_complete(self.run_bots())
        except Exception as e:
            self.logger.error(f"Ошибка в event loop: {e}")
        finally:
            self.loop.close()
    
    def stop(self):
        """Остановка ботов"""
        self.running = False
        if self.loop and self.loop.is_running():
            self.loop.stop()
        self.logger.info("Боты остановлены")
        self.status_signal.emit("client", False)
        self.status_signal.emit("admin", False)

# ===================== ГЛАВНОЕ ОКНО =====================

class MainWindow(QMainWindow):
    """Главное окно приложения"""
    
    def __init__(self):
        super().__init__()
        self.bot_thread = None
        self.init_ui()
        self.apply_dark_theme()
        self.load_settings()
    
    def init_ui(self):
        """Инициализация интерфейса"""
        self.setWindowTitle("🤖 Telegram Bot Manager")
        self.setGeometry(100, 100, 1300, 850)
        
        # Центральный виджет
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        # Верхняя панель управления
        control_panel = self.create_control_panel()
        main_layout.addWidget(control_panel)
        
        # Основной контент (вкладки)
        self.tab_widget = QTabWidget()
        main_layout.addWidget(self.tab_widget)
        
        # Вкладки
        self.create_control_tab()
        self.create_categories_tab()
        self.create_orders_tab()
        self.create_logs_tab()
        self.create_settings_tab()
        
        # Строка состояния
        self.status_bar = self.statusBar()
        self.status_label = QLabel("Готов к работе")
        self.status_bar.addWidget(self.status_label)
        
        self.bot_status_label = QLabel("🤖 Боты: Отключены")
        self.status_bar.addPermanentWidget(self.bot_status_label)
    
    def create_control_panel(self) -> QWidget:
        """Создание панели управления"""
        panel = QWidget()
        layout = QHBoxLayout(panel)
        
        self.start_button = QPushButton("▶ Запустить ботов")
        self.start_button.clicked.connect(self.start_bots)
        self.start_button.setMinimumHeight(40)
        
        self.stop_button = QPushButton("⏹ Остановить ботов")
        self.stop_button.clicked.connect(self.stop_bots)
        self.stop_button.setEnabled(False)
        self.stop_button.setMinimumHeight(40)
        
        self.restart_button = QPushButton("🔄 Перезапустить")
        self.restart_button.clicked.connect(self.restart_bots)
        self.restart_button.setEnabled(False)
        self.restart_button.setMinimumHeight(40)
        
        layout.addWidget(self.start_button)
        layout.addWidget(self.stop_button)
        layout.addWidget(self.restart_button)
        layout.addStretch()
        
        return panel
    
    def create_control_tab(self):
        """Создание вкладки управления"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        info_group = QGroupBox("Информация о ботах")
        info_layout = QFormLayout()
        
        self.client_bot_info = QLabel("Не запущен")
        self.admin_bot_info = QLabel("Не запущен")
        self.proxy_status = QLabel("Отключен")
        
        info_layout.addRow("Клиентский бот:", self.client_bot_info)
        info_layout.addRow("Админский бот:", self.admin_bot_info)
        info_layout.addRow("Прокси:", self.proxy_status)
        
        info_group.setLayout(info_layout)
        layout.addWidget(info_group)
        layout.addStretch()
        
        self.tab_widget.addTab(widget, "📊 Управление")
    
    def create_categories_tab(self):
        """Создание вкладки управления категориями"""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        
        # Левая панель с деревом
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        
        left_layout.addWidget(QLabel("<b style='color: white;'>Структура категорий</b>"))
        
        self.category_tree = QTreeWidget()
        self.category_tree.setHeaderLabel("Категории")
        self.category_tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.category_tree.customContextMenuRequested.connect(self.show_category_context_menu)
        self.category_tree.itemClicked.connect(self.on_category_selected)
        left_layout.addWidget(self.category_tree)
        
        # Кнопки управления
        btn_layout = QHBoxLayout()
        add_category_btn = QPushButton("➕ Категория")
        add_category_btn.clicked.connect(self.add_category)
        add_subcategory_btn = QPushButton("📂 Подкатегория")
        add_subcategory_btn.clicked.connect(self.add_subcategory)
        add_brand_btn = QPushButton("🏷 Бренд")
        add_brand_btn.clicked.connect(self.add_brand)
        add_model_btn = QPushButton("📱 Модель")
        add_model_btn.clicked.connect(self.add_model)
        
        btn_layout.addWidget(add_category_btn)
        btn_layout.addWidget(add_subcategory_btn)
        btn_layout.addWidget(add_brand_btn)
        btn_layout.addWidget(add_model_btn)
        left_layout.addLayout(btn_layout)
        
        # Правая панель редактирования
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        
        right_layout.addWidget(QLabel("<b style='color: white;'>Редактирование</b>"))
        
        self.selected_path_label = QLabel("Ничего не выбрано")
        self.selected_path_label.setWordWrap(True)
        right_layout.addWidget(self.selected_path_label)
        
        right_layout.addWidget(QLabel("Новое название:"))
        self.edit_name_input = QLineEdit()
        self.edit_name_input.setPlaceholderText("Введите название")
        right_layout.addWidget(self.edit_name_input)
        
        btn_edit_layout = QHBoxLayout()
        rename_btn = QPushButton("✏ Переименовать")
        rename_btn.clicked.connect(self.rename_item)
        delete_btn = QPushButton("🗑 Удалить")
        delete_btn.clicked.connect(self.delete_selected)
        
        btn_edit_layout.addWidget(rename_btn)
        btn_edit_layout.addWidget(delete_btn)
        right_layout.addLayout(btn_edit_layout)
        
        right_layout.addStretch()
        
        # Разделитель
        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setSizes([500, 300])
        
        layout.addWidget(splitter)
        self.tab_widget.addTab(widget, "📂 Категории")
        
        self.update_category_tree()
    
    def create_orders_tab(self):
        """Создание вкладки заказов"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        toolbar = QHBoxLayout()
        toolbar.addWidget(QLabel("Заказы:"))
        refresh_btn = QPushButton("🔄 Обновить")
        refresh_btn.clicked.connect(self.update_orders_list)
        toolbar.addWidget(refresh_btn)
        toolbar.addStretch()
        layout.addLayout(toolbar)
        
        self.orders_tree = QTreeWidget()
        self.orders_tree.setHeaderLabels(["ID", "Дата", "Клиент", "Товар/Услуга", "Статус"])
        self.orders_tree.setAlternatingRowColors(True)
        self.orders_tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.orders_tree.customContextMenuRequested.connect(self.show_order_context_menu)
        
        header = self.orders_tree.header()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.Stretch)
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        
        layout.addWidget(self.orders_tree)
        
        details_group = QGroupBox("Детали заказа")
        details_layout = QVBoxLayout()
        
        self.order_details = QTextEdit()
        self.order_details.setReadOnly(True)
        self.order_details.setMaximumHeight(150)
        details_layout.addWidget(self.order_details)
        
        details_group.setLayout(details_layout)
        layout.addWidget(details_group)
        
        self.tab_widget.addTab(widget, "📋 Заказы")
        self.orders_tree.itemSelectionChanged.connect(self.show_order_details)
    
    def create_logs_tab(self):
        """Создание вкладки логов"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        control_layout = QHBoxLayout()
        control_layout.addWidget(QLabel("Логи:"))
        
        clear_btn = QPushButton("🗑 Очистить")
        clear_btn.clicked.connect(lambda: self.log_text.clear())
        control_layout.addWidget(clear_btn)
        
        self.auto_scroll_check = QCheckBox("Автопрокрутка")
        self.auto_scroll_check.setChecked(True)
        control_layout.addWidget(self.auto_scroll_check)
        control_layout.addStretch()
        
        layout.addLayout(control_layout)
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setFont(QFont("Consolas", 10))
        layout.addWidget(self.log_text)
        
        self.tab_widget.addTab(widget, "📝 Логи")
    
    def create_settings_tab(self):
        """Создание вкладки настроек"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        bots_group = QGroupBox("Настройки ботов")
        bots_layout = QFormLayout()
        
        self.client_token_input = QLineEdit()
        self.client_token_input.setEchoMode(QLineEdit.Password)
        self.admin_token_input = QLineEdit()
        self.admin_token_input.setEchoMode(QLineEdit.Password)
        self.manager_chat_input = QLineEdit()
        
        bots_layout.addRow("Токен клиентского бота:", self.client_token_input)
        bots_layout.addRow("Токен админского бота:", self.admin_token_input)
        bots_layout.addRow("ID чата менеджера:", self.manager_chat_input)
        
        bots_group.setLayout(bots_layout)
        layout.addWidget(bots_group)
        
        proxy_group = QGroupBox("Настройки прокси")
        proxy_layout = QFormLayout()
        
        self.use_proxy_check = QCheckBox("Использовать прокси")
        self.proxy_url_input = QLineEdit()
        self.proxy_url_input.setPlaceholderText("http://127.0.0.1:10809")
        
        proxy_layout.addRow(self.use_proxy_check)
        proxy_layout.addRow("URL прокси:", self.proxy_url_input)
        
        proxy_group.setLayout(proxy_layout)
        layout.addWidget(proxy_group)
        
        buttons_layout = QHBoxLayout()
        save_btn = QPushButton("💾 Сохранить настройки")
        save_btn.clicked.connect(self.save_settings)
        test_btn = QPushButton("🔌 Проверить подключение")
        test_btn.clicked.connect(self.test_connection)
        
        buttons_layout.addWidget(save_btn)
        buttons_layout.addWidget(test_btn)
        buttons_layout.addStretch()
        
        layout.addLayout(buttons_layout)
        layout.addStretch()
        
        self.tab_widget.addTab(widget, "⚙️ Настройки")
    
    def apply_dark_theme(self):
        """Применение темной темы с белым текстом"""
        palette = QPalette()
        
        # Основные цвета
        palette.setColor(QPalette.Window, QColor(30, 30, 30))
        palette.setColor(QPalette.WindowText, QColor(255, 255, 255))  # Белый текст
        palette.setColor(QPalette.Base, QColor(20, 20, 20))
        palette.setColor(QPalette.AlternateBase, QColor(40, 40, 40))
        palette.setColor(QPalette.ToolTipBase, QColor(0, 0, 0))
        palette.setColor(QPalette.ToolTipText, QColor(255, 255, 255))  # Белый текст
        palette.setColor(QPalette.Text, QColor(255, 255, 255))  # Белый текст
        palette.setColor(QPalette.Button, QColor(45, 45, 45))
        palette.setColor(QPalette.ButtonText, QColor(255, 255, 255))  # Белый текст
        palette.setColor(QPalette.BrightText, Qt.red)
        palette.setColor(QPalette.Link, QColor(42, 130, 218))
        palette.setColor(QPalette.Highlight, QColor(42, 130, 218))
        palette.setColor(QPalette.HighlightedText, QColor(255, 255, 255))
        
        # Цвета для неактивных элементов
        palette.setColor(QPalette.Disabled, QPalette.Text, QColor(150, 150, 150))
        palette.setColor(QPalette.Disabled, QPalette.ButtonText, QColor(150, 150, 150))
        palette.setColor(QPalette.Disabled, QPalette.WindowText, QColor(150, 150, 150))
        
        self.setPalette(palette)
        
        # Стили для всех виджетов
        self.setStyleSheet("""
            QWidget {
                color: #ffffff;
            }
            QGroupBox {
                font-weight: bold;
                border: 2px solid #555;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
                color: #ffffff;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
                color: #ffffff;
            }
            QPushButton {
                background-color: #3a3a3a;
                border: 1px solid #555;
                border-radius: 4px;
                padding: 5px 10px;
                font-weight: bold;
                color: #ffffff;
            }
            QPushButton:hover {
                background-color: #4a4a4a;
            }
            QPushButton:pressed {
                background-color: #2a2a2a;
            }
            QPushButton:disabled {
                color: #888888;
            }
            QLineEdit, QTextEdit, QTreeWidget, QComboBox, QSpinBox {
                background-color: #1a1a1a;
                border: 1px solid #555;
                border-radius: 3px;
                padding: 3px;
                color: #ffffff;
            }
            QLineEdit:focus, QTextEdit:focus, QComboBox:focus {
                border: 1px solid #2a82da;
            }
            QTabWidget::pane {
                border: 1px solid #555;
                background-color: #2a2a2a;
            }
            QTabBar::tab {
                background-color: #3a3a3a;
                padding: 8px 15px;
                margin-right: 2px;
                color: #ffffff;
            }
            QTabBar::tab:selected {
                background-color: #4a4a4a;
                border-bottom: 2px solid #2a82da;
            }
            QTabBar::tab:hover {
                background-color: #4a4a4a;
            }
            QHeaderView::section {
                background-color: #3a3a3a;
                padding: 5px;
                border: 1px solid #555;
                font-weight: bold;
                color: #ffffff;
            }
            QTreeWidget::item {
                color: #ffffff;
                padding: 3px;
            }
            QTreeWidget::item:hover {
                background-color: #3a3a3a;
            }
            QTreeWidget::item:selected {
                background-color: #2a82da;
            }
            QScrollBar:vertical {
                background-color: #2a2a2a;
                width: 12px;
                border-radius: 6px;
            }
            QScrollBar::handle:vertical {
                background-color: #5a5a5a;
                border-radius: 6px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover {
                background-color: #6a6a6a;
            }
            QScrollBar:horizontal {
                background-color: #2a2a2a;
                height: 12px;
                border-radius: 6px;
            }
            QScrollBar::handle:horizontal {
                background-color: #5a5a5a;
                border-radius: 6px;
                min-width: 20px;
            }
            QScrollBar::handle:horizontal:hover {
                background-color: #6a6a6a;
            }
            QStatusBar {
                background-color: #2a2a2a;
                color: #cccccc;
            }
            QLabel {
                color: #ffffff;
            }
            QCheckBox {
                color: #ffffff;
            }
            QCheckBox::indicator {
                width: 15px;
                height: 15px;
                background-color: #1a1a1a;
                border: 1px solid #555;
                border-radius: 3px;
            }
            QCheckBox::indicator:checked {
                background-color: #2a82da;
                border-color: #2a82da;
            }
            QComboBox {
                color: #ffffff;
                padding: 5px;
            }
            QComboBox::drop-down {
                border: none;
                width: 20px;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 5px solid #ffffff;
                margin-right: 5px;
            }
            QComboBox QAbstractItemView {
                background-color: #1a1a1a;
                color: #ffffff;
                selection-background-color: #2a82da;
            }
        """)
    
    def load_settings(self):
        """Загрузка настроек"""
        self.client_token_input.setText(config.config.get('client_bot_token', ''))
        self.admin_token_input.setText(config.config.get('admin_bot_token', ''))
        self.manager_chat_input.setText(config.config.get('manager_chat_id', ''))
        self.use_proxy_check.setChecked(config.config.get('use_proxy', True))
        self.proxy_url_input.setText(config.config.get('proxy_url', 'http://127.0.0.1:10809'))
    
    def save_settings(self):
        """Сохранение настроек"""
        config.config['client_bot_token'] = self.client_token_input.text()
        config.config['admin_bot_token'] = self.admin_token_input.text()
        config.config['manager_chat_id'] = self.manager_chat_input.text()
        config.config['use_proxy'] = self.use_proxy_check.isChecked()
        config.config['proxy_url'] = self.proxy_url_input.text()
        config.save_config()
        QMessageBox.information(self, "Успех", "Настройки сохранены!")
    
    def test_connection(self):
        """Проверка подключения"""
        async def test():
            try:
                session = None
                if self.use_proxy_check.isChecked():
                    session = AiohttpSession(proxy=self.proxy_url_input.text())
                    bot = Bot(token=self.client_token_input.text(), session=session)
                else:
                    bot = Bot(token=self.client_token_input.text())
                
                me = await bot.get_me()
                QMessageBox.information(self, "Успех", f"Подключение успешно!\nБот: @{me.username}")
                await bot.session.close()
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось подключиться:\n{str(e)}")
        
        asyncio.run(test())
    
    def update_category_tree(self):
        """Обновление дерева категорий"""
        self.category_tree.clear()
        
        for category, subcats in config.categories.items():
            cat_item = QTreeWidgetItem([category])
            cat_item.setData(0, Qt.UserRole, {"type": "category", "name": category})
            
            for subcat, brands in subcats.items():
                subcat_item = QTreeWidgetItem([subcat])
                subcat_item.setData(0, Qt.UserRole, {"type": "subcategory", "name": subcat, "parent": category})
                
                if isinstance(brands, dict):
                    for brand, models in brands.items():
                        brand_item = QTreeWidgetItem([brand])
                        brand_item.setData(0, Qt.UserRole, {"type": "brand", "name": brand, "parent": subcat, "category": category})
                        
                        for model in models:
                            model_item = QTreeWidgetItem([model])
                            model_item.setData(0, Qt.UserRole, {"type": "model", "name": model, "parent": brand, "subcategory": subcat, "category": category})
                            brand_item.addChild(model_item)
                        
                        subcat_item.addChild(brand_item)
                elif isinstance(brands, list):
                    for model in brands:
                        model_item = QTreeWidgetItem([model])
                        model_item.setData(0, Qt.UserRole, {"type": "model", "name": model, "parent": subcat, "category": category})
                        subcat_item.addChild(model_item)
                
                cat_item.addChild(subcat_item)
            
            self.category_tree.addTopLevelItem(cat_item)
        
        self.category_tree.expandAll()
    
    def on_category_selected(self, item):
        """Обработка выбора элемента в дереве"""
        data = item.data(0, Qt.UserRole)
        if data:
            path = []
            if data['type'] == 'category':
                path = [data['name']]
            elif data['type'] == 'subcategory':
                path = [data['parent'], data['name']]
            elif data['type'] == 'brand':
                path = [data['category'], data['parent'], data['name']]
            elif data['type'] == 'model':
                if 'parent' in data and data['parent']:
                    path = [data['category'], data['subcategory'], data['parent'], data['name']]
                else:
                    path = [data['category'], data['parent'], data['name']]
            
            self.selected_path_label.setText(" → ".join(path))
            self.edit_name_input.setText(data['name'])
    
    def add_category(self):
        """Добавление категории"""
        name, ok = QInputDialog.getText(self, "Новая категория", "Название категории:")
        if ok and name:
            if name not in config.categories:
                config.categories[name] = {}
                config.save_categories()
                self.update_category_tree()
            else:
                QMessageBox.warning(self, "Ошибка", "Такая категория уже существует")
    
    def add_subcategory(self):
        """Добавление подкатегории"""
        categories = list(config.categories.keys())
        if not categories:
            QMessageBox.warning(self, "Ошибка", "Сначала создайте категорию")
            return
        
        category, ok = QInputDialog.getItem(self, "Выбор категории", "Категория:", categories, 0, False)
        if ok and category:
            name, ok2 = QInputDialog.getText(self, "Новая подкатегория", f"Подкатегория для {category}:")
            if ok2 and name:
                if name not in config.categories[category]:
                    # Спрашиваем, есть ли бренды
                    has_brands = QMessageBox.question(self, "Бренды", 
                        "Добавить бренды для этой подкатегории?",
                        QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes
                    
                    if has_brands:
                        config.categories[category][name] = {}
                    else:
                        config.categories[category][name] = []
                    
                    config.save_categories()
                    self.update_category_tree()
                else:
                    QMessageBox.warning(self, "Ошибка", "Такая подкатегория уже существует")
    
    def add_brand(self):
        """Добавление бренда"""
        item = self.category_tree.currentItem()
        if not item:
            QMessageBox.warning(self, "Ошибка", "Выберите подкатегорию")
            return
        
        data = item.data(0, Qt.UserRole)
        if not data or data['type'] not in ['subcategory']:
            QMessageBox.warning(self, "Ошибка", "Выберите подкатегорию (не бренд или модель)")
            return
        
        category = data['parent'] if data['type'] == 'subcategory' else data['category']
        subcategory = data['name']
        
        if not isinstance(config.categories[category][subcategory], dict):
            config.categories[category][subcategory] = {}
            config.save_categories()
        
        name, ok = QInputDialog.getText(self, "Новый бренд", f"Бренд для {subcategory}:")
        if ok and name:
            if name not in config.categories[category][subcategory]:
                config.categories[category][subcategory][name] = []
                config.save_categories()
                self.update_category_tree()
            else:
                QMessageBox.warning(self, "Ошибка", "Такой бренд уже существует")
    
    def add_model(self):
        """Добавление модели"""
        item = self.category_tree.currentItem()
        if not item:
            QMessageBox.warning(self, "Ошибка", "Выберите бренд или подкатегорию")
            return
        
        data = item.data(0, Qt.UserRole)
        if not data:
            return
        
        name, ok = QInputDialog.getText(self, "Новая модель", "Название модели:")
        if not ok or not name:
            return
        
        if data['type'] == 'brand':
            category = data['category']
            subcategory = data['parent']
            brand = data['name']
            config.categories[category][subcategory][brand].append(name)
        elif data['type'] == 'subcategory':
            category = data['parent']
            subcategory = data['name']
            if isinstance(config.categories[category][subcategory], list):
                config.categories[category][subcategory].append(name)
            else:
                QMessageBox.warning(self, "Ошибка", "Сначала добавьте бренд")
                return
        else:
            QMessageBox.warning(self, "Ошибка", "Выберите бренд или подкатегорию без брендов")
            return
        
        config.save_categories()
        self.update_category_tree()
    
    def rename_item(self):
        """Переименование элемента"""
        item = self.category_tree.currentItem()
        if not item:
            return
        
        data = item.data(0, Qt.UserRole)
        if not data:
            return
        
        new_name = self.edit_name_input.text().strip()
        if not new_name:
            return
        
        old_name = data['name']
        
        if data['type'] == 'category':
            if new_name != old_name:
                config.categories[new_name] = config.categories.pop(old_name)
        elif data['type'] == 'subcategory':
            category = data['parent']
            config.categories[category][new_name] = config.categories[category].pop(old_name)
        elif data['type'] == 'brand':
            category = data['category']
            subcategory = data['parent']
            config.categories[category][subcategory][new_name] = config.categories[category][subcategory].pop(old_name)
        elif data['type'] == 'model':
            category = data['category']
            subcategory = data['subcategory']
            if 'parent' in data and data['parent']:
                brand = data['parent']
                models = config.categories[category][subcategory][brand]
                models[models.index(old_name)] = new_name
            else:
                models = config.categories[category][subcategory]
                models[models.index(old_name)] = new_name
        
        config.save_categories()
        self.update_category_tree()
        self.edit_name_input.clear()
    
    def delete_selected(self):
        """Удаление выбранного элемента"""
        item = self.category_tree.currentItem()
        if not item:
            return
        
        data = item.data(0, Qt.UserRole)
        if not data:
            return
        
        reply = QMessageBox.question(self, "Подтверждение",
            f"Удалить '{data['name']}'?",
            QMessageBox.Yes | QMessageBox.No)
        
        if reply != QMessageBox.Yes:
            return
        
        if data['type'] == 'category':
            del config.categories[data['name']]
        elif data['type'] == 'subcategory':
            del config.categories[data['parent']][data['name']]
        elif data['type'] == 'brand':
            del config.categories[data['category']][data['parent']][data['name']]
        elif data['type'] == 'model':
            category = data['category']
            subcategory = data['subcategory']
            if 'parent' in data and data['parent']:
                brand = data['parent']
                config.categories[category][subcategory][brand].remove(data['name'])
            else:
                config.categories[category][subcategory].remove(data['name'])
        
        config.save_categories()
        self.update_category_tree()
    
    def show_category_context_menu(self, pos):
        """Контекстное меню"""
        item = self.category_tree.itemAt(pos)
        if not item:
            return
        
        menu = QMenu()
        menu.setStyleSheet("QMenu { background-color: #2a2a2a; color: #ffffff; border: 1px solid #555; } QMenu::item { padding: 5px 20px; } QMenu::item:selected { background-color: #2a82da; }")
        
        delete_action = QAction("🗑 Удалить", menu)
        delete_action.triggered.connect(self.delete_selected)
        menu.addAction(delete_action)
        
        menu.exec_(self.category_tree.mapToGlobal(pos))
    
    def update_orders_list(self):
        """Обновление списка заказов"""
        async def load_orders():
            orders = await Database.get_orders()
            self.orders_tree.clear()
            
            for order in orders:
                # Формируем описание товара
                desc_parts = [order[6] or ""]
                if order[7]:
                    desc_parts.append(order[7])
                if order[8]:
                    desc_parts.append(order[8])
                if order[9]:
                    desc_parts.append(order[9])
                
                description = " → ".join(filter(None, desc_parts))
                
                item = QTreeWidgetItem([
                    str(order[0]),
                    order[11][:16] if order[11] else "",
                    f"{order[3]} (@{order[2]})",
                    description,
                    order[12] or "new"
                ])
                item.setData(0, Qt.UserRole, order)
                self.orders_tree.addTopLevelItem(item)
        
        asyncio.run(load_orders())
    
    def show_order_details(self):
        """Показ деталей заказа"""
        current = self.orders_tree.currentItem()
        if not current:
            return
        
        order = current.data(0, Qt.UserRole)
        if order:
            desc_parts = [order[6] or ""]
            if order[7]:
                desc_parts.append(order[7])
            if order[8]:
                desc_parts.append(order[8])
            if order[9]:
                desc_parts.append(order[9])
            
            description = " → ".join(filter(None, desc_parts))
            
            details = (
                f"<b>Заказ №{order[0]}</b>\n\n"
                f"<b>Клиент:</b> {order[3]} (@{order[2]})\n"
                f"<b>User ID:</b> {order[1]}\n"
                f"<b>Дата:</b> {order[11]}\n"
                f"<b>Товар/услуга:</b> {description}\n"
                f"<b>Статус:</b> {order[12]}\n\n"
                f"<b>Пожелания:</b>\n{order[10]}"
            )
            self.order_details.setText(details)
    
    def show_order_context_menu(self, pos):
        """Контекстное меню заказа"""
        item = self.orders_tree.itemAt(pos)
        if not item:
            return
        
        order = item.data(0, Qt.UserRole)
        
        menu = QMenu()
        menu.setStyleSheet("QMenu { background-color: #2a2a2a; color: #ffffff; border: 1px solid #555; } QMenu::item { padding: 5px 20px; } QMenu::item:selected { background-color: #2a82da; }")
        
        status_menu = menu.addMenu("📊 Изменить статус")
        status_menu.setStyleSheet(menu.styleSheet())
        
        statuses = ["new", "processing", "completed", "cancelled"]
        status_names = {
            "new": "🆕 Новый",
            "processing": "⚙️ В обработке",
            "completed": "✅ Выполнен",
            "cancelled": "❌ Отменен"
        }
        
        for status in statuses:
            action = QAction(status_names[status], menu)
            action.triggered.connect(lambda checked, s=status, o=order: self.change_order_status(o, s))
            status_menu.addAction(action)
        
        menu.addSeparator()
        
        refresh_action = QAction("🔄 Обновить", menu)
        refresh_action.triggered.connect(self.update_orders_list)
        menu.addAction(refresh_action)
        
        menu.exec_(self.orders_tree.mapToGlobal(pos))
    
    def change_order_status(self, order, status):
        """Изменение статуса"""
        async def update():
            await Database.update_order_status(order[0], status)
            self.update_orders_list()
        
        asyncio.run(update())
    
    def start_bots(self):
        """Запуск ботов"""
        if not config.config.get('client_bot_token') or not config.config.get('admin_bot_token'):
            QMessageBox.warning(self, "Предупреждение", "Настройте токены ботов во вкладке 'Настройки'")
            return
        
        self.bot_thread = BotThread()
        self.bot_thread.log_signal.connect(self.add_log)
        self.bot_thread.status_signal.connect(self.update_bot_status)
        self.bot_thread.start()
        
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.restart_button.setEnabled(True)
        self.status_label.setText("Боты запущены")
    
    def stop_bots(self):
        """Остановка ботов"""
        if self.bot_thread:
            self.bot_thread.stop()
            self.bot_thread.wait()
            self.bot_thread = None
        
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.restart_button.setEnabled(False)
        self.status_label.setText("Боты остановлены")
        self.bot_status_label.setText("🤖 Боты: Отключены")
        self.client_bot_info.setText("Не запущен")
        self.admin_bot_info.setText("Не запущен")
    
    def restart_bots(self):
        """Перезапуск"""
        self.stop_bots()
        QTimer.singleShot(1000, self.start_bots)
    
    def update_bot_status(self, bot_type: str, status: bool):
        """Обновление статуса"""
        status_text = "✅ Запущен" if status else "❌ Отключен"
        
        if bot_type == "client":
            self.client_bot_info.setText(status_text)
        elif bot_type == "admin":
            self.admin_bot_info.setText(status_text)
        
        if "✅" in self.client_bot_info.text() and "✅" in self.admin_bot_info.text():
            self.bot_status_label.setText("🤖 Боты: Работают")
        else:
            self.bot_status_label.setText("🤖 Боты: Частично запущены")
        
        if config.config.get('use_proxy'):
            self.proxy_status.setText(f"✅ {config.config.get('proxy_url', '')}")
        else:
            self.proxy_status.setText("❌ Отключен")
    
    def add_log(self, message: str):
        """Добавление лога"""
        self.log_text.append(message)
        if self.auto_scroll_check.isChecked():
            self.log_text.verticalScrollBar().setValue(
                self.log_text.verticalScrollBar().maximum()
            )
    
    def closeEvent(self, event):
        """Закрытие окна"""
        if self.bot_thread:
            self.stop_bots()
        event.accept()

# ===================== ТОЧКА ВХОДА =====================

def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()