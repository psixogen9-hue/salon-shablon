"""
Состояния Finite State Machine (FSM) для бота
"""

from aiogram.fsm.state import State, StatesGroup


class BookingState(StatesGroup):
    """Состояния процесса записи"""
    selecting_date = State()      # Выбор даты
    selecting_time = State()      # Выбор времени
    entering_name = State()         # Ввод имени
    entering_phone = State()        # Ввод телефона
    confirming = State()          # Подтверждение записи
