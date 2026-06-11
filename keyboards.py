from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder

def get_service_keyboard() -> ReplyKeyboardMarkup:
    """Главное меню выбора услуги."""
    builder = ReplyKeyboardBuilder()
    builder.row(
        KeyboardButton(text="🌐 Создание сайта"),
        KeyboardButton(text="🎨 Дизайн"),
    )
    builder.row(
        KeyboardButton(text="📱 SMM продвижение"),
        KeyboardButton(text="📝 Копирайтинг"),
    )
    builder.row(KeyboardButton(text="❌ Отменить заказ"))
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)

def get_confirm_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура подтверждения заказа."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Подтвердить", callback_data="confirm_order"),
        InlineKeyboardButton(text="✏️ Изменить", callback_data="edit_order"),
    )
    builder.row(InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_order"))
    return builder.as_markup()

def get_cancel_keyboard() -> ReplyKeyboardMarkup:
    """Клавиатура с единственной кнопкой отмены."""
    builder = ReplyKeyboardBuilder()
    builder.add(KeyboardButton(text="❌ Отменить заказ"))
    return builder.as_markup(resize_keyboard=True)