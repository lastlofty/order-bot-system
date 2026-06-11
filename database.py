import aiosqlite
from datetime import datetime
from config import DATABASE_NAME

async def init_db():
    """Создаёт таблицу заказов, если её нет."""
    async with aiosqlite.connect(DATABASE_NAME) as db:
        await db.execute('''
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                username TEXT,
                full_name TEXT,
                service_type TEXT NOT NULL,
                preferences TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status TEXT DEFAULT 'new'
            )
        ''')
        await db.commit()

async def save_order(user_id: int, username: str, full_name: str,
                     service_type: str, preferences: str) -> int:
    """Сохраняет заказ в БД и возвращает его ID."""
    async with aiosqlite.connect(DATABASE_NAME) as db:
        cursor = await db.execute('''
            INSERT INTO orders (user_id, username, full_name, service_type, preferences, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (user_id, username, full_name, service_type, preferences, datetime.now()))
        await db.commit()
        return cursor.lastrowid

async def get_order(order_id: int):
    """Получает заказ по ID."""
    async with aiosqlite.connect(DATABASE_NAME) as db:
        async with db.execute('SELECT * FROM orders WHERE id = ?', (order_id,)) as cursor:
            return await cursor.fetchone()