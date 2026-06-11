from aiogram.fsm.state import State, StatesGroup

class OrderCreation(StatesGroup):
    choosing_service = State()       # Выбор типа услуги
    entering_preferences = State()   # Ввод предпочтений
    confirm = State()                # Подтверждение заказа