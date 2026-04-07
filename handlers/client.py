"""
Обработчики для клиентов (запись, отмена, просмотр)
"""

from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

import config
from database import db
from keyboards import (
    get_main_menu, get_dates_keyboard, get_time_keyboard,
    get_confirmation_keyboard, get_cancel_booking_keyboard,
    get_prices_keyboard, get_portfolio_keyboard, get_subscription_keyboard
)
from states import BookingState
from utils.scheduler import scheduler
from .common import check_user_subscription
from admin_notifier import send_booking_to_admin_bot

router = Router()


def format_prices() -> str:
    """Форматирует прайс-лист красиво"""
    lines = ["💎 <b>✨ Прайс-лист услуг ✨</b>\n"]

    for name, info in config.SERVICES.items():
        lines.append(
            f"\n{info['emoji']} <b>{name}</b>"
            f"\n   💰 {info['price']}₽  |  ⏱ {info['duration']}"
            f"\n   📝 {info['description']}"
            f"\n   {'─' * 30}"
        )

    lines.append("\n🎁 <b>С первым посещением скидка 15%!</b>")
    return "\n".join(lines)


# ==================== ПРАЙСЫ И ПОРТФОЛИО ====================

@router.callback_query(F.data == "prices")
async def show_prices(callback: CallbackQuery, state: FSMContext):
    """Показать прайсы с подробным описанием"""
    await state.clear()

    await callback.message.edit_text(
        text=format_prices(),
        reply_markup=get_prices_keyboard(),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "portfolio")
async def show_portfolio(callback: CallbackQuery, state: FSMContext):
    """Показать портфолио"""
    await state.clear()

    portfolio_text = """
✨ <b>Портфолио мастера</b> ✨

<b>📸 Наши работы:</b>
На Pinterest собраны примеры всех видов наращивания:
• Классическое — естественный эффект
• 2D — объёмная красота
• 3D — максимальная выразительность

<b>💝 Более 500+ довольных клиенток!</b>

<b>🎨 Что вы найдёте в портфолио:</b>
• Фото "до и после"
• Разные изгибы и длины
• Примеры работ разной сложности
• Рекомендации по уходу

Нажмите кнопку ниже, чтобы посмотреть 👇
"""

    await callback.message.edit_text(
        text=portfolio_text,
        reply_markup=get_portfolio_keyboard(),
        parse_mode="HTML"
    )


# ==================== ЗАПИСЬ ====================

@router.callback_query(F.data == "book")
async def start_booking(callback: CallbackQuery, state: FSMContext, bot: Bot):
    """Начало процесса записи с проверкой подписки"""
    await state.clear()

    # Проверка подписки
    is_subscribed = await check_user_subscription(callback.from_user.id, bot)
    if not is_subscribed:
        await callback.message.edit_text(
            text="""
📢 <b>Подпишитесь на наш канал!</b>

✨ В канале Crystal Lashes:
• Фото работ и отзывы
• Специальные акции
• Советы по уходу
• Розыгрыши подарков

<b>Для записи необходимо быть подписчиком.</b>

Нажмите кнопку ниже 👇
""",
            reply_markup=get_subscription_keyboard(),
            parse_mode="HTML"
        )
        return

    # Проверка, есть ли уже запись у пользователя
    existing = db.get_user_appointment(callback.from_user.id)
    if existing:
        await callback.answer(
            text="❌ У вас уже есть активная запись!\n\nОтмените текущую запись, чтобы создать новую.",
            show_alert=True
        )
        return

    # Получаем доступные даты
    available_days = db.get_available_days(limit=30)

    if not available_days:
        await callback.message.edit_text(
            text="""
😔 <b>Свободных дат пока нет</b>

К сожалению, ближайший месяц полностью забронирован.

📞 Свяжитесь с нами:
• Через раздел "Контакты"
• Попросите добавить вас в лист ожидания

Мы обязательно подберём для вас время! 💕
""",
            reply_markup=get_main_menu(),
            parse_mode="HTML"
        )
        return

    await state.set_state(BookingState.selecting_date)

    await callback.message.edit_text(
        text="""
📅 <b>Запись на процедуру</b>

Выберите удобную дату из доступных:

💡 <i>Показаны даты на ближайший месяц</i>
""",
        reply_markup=get_dates_keyboard(available_days),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "back_to_dates", BookingState.selecting_time)
async def back_to_dates(callback: CallbackQuery, state: FSMContext):
    """Возврат к выбору даты"""
    available_days = db.get_available_days(limit=30)
    await state.set_state(BookingState.selecting_date)

    await callback.message.edit_text(
        text="📅 <b>Выберите дату записи:</b>",
        reply_markup=get_dates_keyboard(available_days),
        parse_mode="HTML"
    )


@router.callback_query(F.data.startswith("date_"), BookingState.selecting_date)
async def process_date_selection(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора даты"""
    date_str = callback.data.replace("date_", "")

    # Сохраняем дату в состоянии
    await state.update_data(selected_date=date_str)

    # Получаем доступное время
    available_slots = db.get_available_slots(date_str)

    if not available_slots:
        await callback.answer(
            text="❌ Эта дата уже занята, выберите другую",
            show_alert=True
        )
        return

    await state.set_state(BookingState.selecting_time)

    # Форматируем дату красиво
    date_obj = datetime.strptime(date_str, '%Y-%m-%d')
    weekdays = ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота', 'Воскресенье']
    weekday = weekdays[date_obj.weekday()]
    formatted_date = date_obj.strftime('%d.%m.%Y')

    await callback.message.edit_text(
        text=f"""
🗓 <b>Выбрана дата:</b> {formatted_date} ({weekday})

🕐 Теперь выберите удобное время:
""",
        reply_markup=get_time_keyboard(available_slots),
        parse_mode="HTML"
    )


@router.callback_query(F.data.startswith("time_"), BookingState.selecting_time)
async def process_time_selection(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора времени"""
    slot_id = int(callback.data.replace("time_", ""))

    # Проверяем, не занят ли слот
    slots = db.get_available_slots((await state.get_data()).get("selected_date"))
    if not any(s['id'] == slot_id for s in slots):
        await callback.answer(
            text="❌ Это время уже занято, выберите другое",
            show_alert=True
        )
        return

    await state.update_data(selected_slot_id=slot_id)
    await state.set_state(BookingState.entering_name)

    await callback.message.edit_text(
        text="""
✏️ <b>Введите ваше имя:</b>

💡 Например: Анна, Мария, Екатерина

Это имя будет указано в записи.
""",
        parse_mode="HTML"
    )


@router.message(BookingState.entering_name)
async def process_name(message: Message, state: FSMContext):
    """Обработка ввода имени"""
    name = message.text.strip()

    if len(name) < 2 or len(name) > 50:
        await message.answer(
            "❌ <b>Имя должно быть от 2 до 50 символов.</b>\n"
            "Пожалуйста, введите корректное имя:"
        )
        return

    await state.update_data(client_name=name)
    await state.set_state(BookingState.entering_phone)

    await message.answer(
        """
📱 <b>Введите номер телефона:</b>

💡 Форматы:
• +7 (999) 123-45-67
• 89991234567
• +79991234567

Мы свяжемся с вами по этому номеру
в случае изменений в записи.
""",
        parse_mode="HTML"
    )


@router.message(BookingState.entering_phone)
async def process_phone(message: Message, state: FSMContext, bot: Bot):
    """Обработка ввода телефона и показ подтверждения"""
    phone = message.text.strip()

    # Простая проверка телефона
    if len(phone) < 10 or len(phone) > 20:
        await message.answer(
            "❌ <b>Некорректный номер телефона.</b>\n"
            "Пожалуйста, введите номер в правильном формате:"
        )
        return

    await state.update_data(client_phone=phone)
    await state.set_state(BookingState.confirming)

    # Получаем все данные
    data = await state.get_data()
    date_str = data['selected_date']
    slot_id = data['selected_slot_id']
    name = data['client_name']

    # Получаем время слота
    slots = db.get_available_slots(date_str)
    time_str = next((s['time'] for s in slots if s['id'] == slot_id), "")

    await state.update_data(selected_time=time_str)

    # Форматируем дату
    date_obj = datetime.strptime(date_str, '%Y-%m-%d')
    weekdays = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']
    weekday = weekdays[date_obj.weekday()]
    formatted_date = date_obj.strftime('%d.%m.%Y')

    await message.answer(
        f"""
📋 <b>Проверьте данные записи:</b>

{'─' * 25}
📅 <b>Дата:</b> {formatted_date} ({weekday})
🕐 <b>Время:</b> {time_str}
👤 <b>Имя:</b> {name}
📱 <b>Телефон:</b> {phone}
{'─' * 25}

✨ <b>Все верно?</b>

Нажмите "✅ Подтвердить запись" для завершения.
""",
        reply_markup=get_confirmation_keyboard(),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "confirm_booking", BookingState.confirming)
async def confirm_booking(callback: CallbackQuery, state: FSMContext, bot: Bot):
    """Подтверждение записи"""
    data = await state.get_data()
    user_id = callback.from_user.id

    # Проверка на существующую запись (double check)
    existing = db.get_user_appointment(user_id)
    if existing:
        await callback.answer(
            text="❌ У вас уже есть запись!",
            show_alert=True
        )
        await state.clear()
        return

    slot_id = data['selected_slot_id']
    date_str = data['selected_date']
    time_str = data['selected_time']
    name = data['client_name']
    phone = data['client_phone']

    # Бронируем слот
    if not db.book_slot(slot_id):
        await callback.answer(
            text="❌ К сожалению, это время уже занято. Выберите другое.",
            show_alert=True
        )
        await state.set_state(BookingState.selecting_time)
        return

    # Создаем запись
    appointment_id = db.create_appointment(user_id, slot_id, name, phone)

    if not appointment_id:
        # Откатываем бронирование
        db.unbook_slot(slot_id)
        await callback.answer(
            text="❌ Ошибка создания записи. Попробуйте снова.",
            show_alert=True
        )
        return

    # Планируем напоминание
    if scheduler:
        await scheduler.schedule_reminder(user_id, time_str, appointment_id, date_str)

    # Отправляем уведомление администратору
    admin_text = (
        f"🔔 <b>✨ НОВАЯ ЗАПИСЬ! ✨</b>\n\n"
        f"{'─' * 25}\n"
        f"📅 <b>Дата:</b> {date_str}\n"
        f"🕐 <b>Время:</b> {time_str}\n"
        f"👤 <b>Имя:</b> {name}\n"
        f"📱 <b>Телефон:</b> {phone}\n"
        f"💬 <b>Telegram:</b> @{callback.from_user.username or 'нет username'}\n"
        f"🆔 <b>ID пользователя:</b> {user_id}\n"
        f"{'─' * 25}"
    )

    try:
        await send_booking_to_admin_bot(admin_text)
    except Exception as e:
        print(f"Ошибка отправки уведомления в админ-бот: {e}")

    # Отправляем в канал
    channel_text = (
        f"📅 <b>✨ Расписание на {date_str} ✨</b>\n"
        f"{'─' * 25}\n"
        f"🕐 {time_str} — <b>❌ ЗАНЯТО</b>\n"
        f"👤 Клиент: {name}\n"
        f"{'─' * 25}"
    )

    try:
        await bot.send_message(config.CHANNEL_ID, channel_text, parse_mode="HTML")
    except Exception as e:
        print(f"Ошибка отправки в канал: {e}")

    await state.clear()

    await callback.message.edit_text(
        f"""
✅ <b>🎉 Запись успешно создана! 🎉</b>

{'─' * 25}
📅 <b>Дата:</b> {date_str}
🕐 <b>Время:</b> {time_str}
👤 <b>Имя:</b> {name}
{'─' * 25}

✨ Ждём вас в {config.STUDIO_INFO['name']}!

💡 Напоминание придёт за 24 часа до визита.

📍 Адрес: {config.STUDIO_INFO['address']}
📞 Телефон: {config.STUDIO_INFO['phone']}

❤️ До встречи!
""",
        reply_markup=get_main_menu(),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "cancel_booking")
async def cancel_booking(callback: CallbackQuery, state: FSMContext):
    """Отмена процесса записи"""
    await state.clear()
    await callback.message.edit_text(
        text="""
❌ <b>Запись отменена</b>

Если передумаете — записаться можно
в любое время через главное меню.

Будем рады видеть вас! 💕
""",
        reply_markup=get_main_menu(),
        parse_mode="HTML"
    )


# ==================== МОЯ ЗАПИСЬ ====================

@router.callback_query(F.data == "my_booking")
async def show_my_booking(callback: CallbackQuery, state: FSMContext):
    """Показать текущую запись пользователя"""
    await state.clear()

    appointment = db.get_user_appointment(callback.from_user.id)

    if not appointment:
        await callback.message.edit_text(
            text="""
📭 <b>У вас нет активных записей</b>

Хотите записаться?
Выберите "📅 Записаться" в меню ниже 👇
""",
            reply_markup=get_cancel_booking_keyboard(has_booking=False),
            parse_mode="HTML"
        )
        return

    # Форматируем дату
    date_obj = datetime.strptime(appointment['date'], '%Y-%m-%d')
    weekdays = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']
    weekday = weekdays[date_obj.weekday()]
    formatted_date = date_obj.strftime('%d.%m.%Y')

    text = (
        f"📋 <b>✨ Ваша активная запись ✨</b>\n\n"
        f"{'─' * 25}\n"
        f"📅 <b>Дата:</b> {formatted_date} ({weekday})\n"
        f"🕐 <b>Время:</b> {appointment['time']}\n"
        f"👤 <b>Имя:</b> {appointment['client_name']}\n"
        f"📱 <b>Телефон:</b> {appointment['client_phone']}\n"
        f"{'─' * 25}\n\n"
        f"📍 <b>Адрес:</b> {config.STUDIO_INFO['address']}\n"
        f"⏰ <b>Приходите за 5 минут до начала</b>\n\n"
        f"💡 Напоминание придёт за 24 часа"
    )

    await callback.message.edit_text(
        text=text,
        reply_markup=get_cancel_booking_keyboard(has_booking=True),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "cancel_my_booking")
async def cancel_my_booking(callback: CallbackQuery, state: FSMContext):
    """Отмена записи пользователем"""
    appointment = db.get_user_appointment(callback.from_user.id)

    if not appointment:
        await callback.answer(
            text="❌ У вас нет активных записей",
            show_alert=True
        )
        return

    # Отменяем напоминание
    if scheduler:
        scheduler.cancel_reminder_by_appointment(appointment['id'])

    # Отменяем запись
    db.cancel_appointment(appointment['id'])

    await callback.message.edit_text(
        text="""
✅ <b>Запись отменена</b>

Ваше время освобождено.

Хотите записаться на другой день?
Выберите "📅 Записаться" в меню ниже 👇

Будем рады видеть вас в другой раз! 💕
""",
        reply_markup=get_main_menu(),
        parse_mode="HTML"
    )

from datetime import datetime  # Добавляем импорт для datetime

