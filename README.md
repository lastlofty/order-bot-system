# Order Bot System

🇷🇺 [Русский](#-русский) · 🇬🇧 [English](#-english)

---

## 🇷🇺 Русский

Система приёма заказов в Telegram на **aiogram 3**: клиентский бот для оформления
заказов по каталогу, админ-бот для управления и уведомления менеджеру в реальном
времени. В комплекте — десктоп-менеджер на **PyQt5** для запуска/остановки ботов
и установка в виде службы Windows через **NSSM**.

### Возможности

- 🛒 **Клиентский бот** — выбор категории (обувь, одежда, услуги), бренда и модели,
  оформление и подтверждение заказа через пошаговый FSM-диалог.
- 🛠 **Админ-бот** — управление заказами и категориями.
- 📨 **Уведомления менеджеру** — каждый новый заказ приходит в чат менеджера.
- 🗂 **Каталог из `categories.json`** — категории/бренды/модели правятся без кода.
- 💾 **Хранение в SQLite** (`aiosqlite`).
- 🖥 **Менеджер ботов** на PyQt5 (`main_app.py`) и сборка в `.exe` (PyInstaller).
- ⚙️ **Служба Windows** через NSSM (скрипты `*_nssm_service.bat`).
- 🌐 Поддержка прокси (для обхода блокировок Telegram API).

### Стек

`Python` · `aiogram 3.13` · `aiosqlite` · `PyQt5` · `PyInstaller` · `NSSM`

### Установка

```bash
pip install -r requirements.txt
cp .env.example .env   # заполните токены ботов и chat_id менеджера
python client_bot.py   # запуск клиентского бота
python admin_bot.py    # запуск админ-бота
```

Или через десктоп-менеджер: `python main_app.py`.

### Конфигурация (`.env`)

| Переменная | Описание |
|---|---|
| `CLIENT_BOT_TOKEN` | Токен клиентского бота (@BotFather) |
| `ADMIN_BOT_TOKEN` | Токен админ-бота |
| `MANAGER_CHAT_ID` | Telegram chat_id менеджера для уведомлений |
| `DATABASE_NAME` | Имя файла БД (по умолчанию `orders.db`) |

> ⚠️ Файлы `.env` и `*.db` не попадают в репозиторий (см. `.gitignore`).

---

## 🇬🇧 English

A Telegram order-taking system built on **aiogram 3**: a client bot for placing
catalog orders, an admin bot for management, and real-time notifications to the
manager. Ships with a **PyQt5** desktop manager to start/stop the bots and a
**NSSM**-based Windows service installer.

### Features

- 🛒 **Client bot** — pick a category (shoes, clothing, services), brand and model,
  then place and confirm an order through a step-by-step FSM dialog.
- 🛠 **Admin bot** — manage orders and categories.
- 📨 **Manager notifications** — every new order is pushed to the manager's chat.
- 🗂 **Catalog from `categories.json`** — edit categories/brands/models without code.
- 💾 **SQLite storage** (`aiosqlite`).
- 🖥 **PyQt5 bot manager** (`main_app.py`) and `.exe` build (PyInstaller).
- ⚙️ **Windows service** via NSSM (`*_nssm_service.bat` scripts).
- 🌐 Proxy support (to bypass Telegram API restrictions).

### Stack

`Python` · `aiogram 3.13` · `aiosqlite` · `PyQt5` · `PyInstaller` · `NSSM`

### Setup

```bash
pip install -r requirements.txt
cp .env.example .env   # fill in bot tokens and the manager chat_id
python client_bot.py   # run the client bot
python admin_bot.py    # run the admin bot
```

Or via the desktop manager: `python main_app.py`.

### Configuration (`.env`)

| Variable | Description |
|---|---|
| `CLIENT_BOT_TOKEN` | Client bot token (@BotFather) |
| `ADMIN_BOT_TOKEN` | Admin bot token |
| `MANAGER_CHAT_ID` | Manager's Telegram chat_id for notifications |
| `DATABASE_NAME` | Database file name (default `orders.db`) |

> ⚠️ `.env` and `*.db` files are excluded from the repo (see `.gitignore`).
