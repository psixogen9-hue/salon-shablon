"""
Модуль inline-клавиатур
"""

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
from aiogram.utils.keyboard import InlineKeyboardBuilder
from datetime import datetime
from typing import List
import config


def get_main_menu() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    # Стартовый интерфейс "как на скрине": каталог в Mini App, остальное в боте
    builder.row(
        InlineKeyboardButton(text="🛍 Открыть каталог товаров 🛍", web_app=WebAppInfo(url=config.WEBAPP_URL))
    )
    builder.row(
        InlineKeyboardButton(text="📦 История заказов", callback_data="orders"),
        InlineKeyboardButton(text="👤 Мой профиль", callback_data="profile"),
    )
    builder.row(
        InlineKeyboardButton(text="❤️ Отзывы", url="https://t.me/s4toshi11"),
    )
    return builder.as_markup()


def get_orders_keyboard(order_rows: list[dict]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for o in order_rows:
        builder.row(
            InlineKeyboardButton(
                text=o["btn"],
                callback_data=f"order_{o['id']}",
            )
        )
    builder.row(InlineKeyboardButton(text="← Главное меню", callback_data="back_to_main"))
    return builder.as_markup()


def get_order_detail_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="← История заказов", callback_data="orders"))
    return builder.as_markup()


def get_dates_keyboard(available_days: List[dict]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for day in available_days:
        date_obj = datetime.strptime(day['date'], '%Y-%m-%d')
        weekdays = {'Mon': 'Пн', 'Tue': 'Вт', 'Wed': 'Ср', 'Thu': 'Чт', 'Fri': 'Пт', 'Sat': 'Сб', 'Sun': 'Вс'}
        weekday = weekdays.get(date_obj.strftime('%a'), date_obj.strftime('%a'))
        builder.row(InlineKeyboardButton(text=f"{date_obj.strftime('%d.%m')} ({weekday})", callback_data=f"date_{day['date']}"))
    builder.row(InlineKeyboardButton(text="Отменить", callback_data="cancel_booking"))
    return builder.as_markup()


def get_time_keyboard(available_slots: List[dict]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    slots_pairs = [available_slots[i:i + 3] for i in range(0, len(available_slots), 3)]
    for pair in slots_pairs:
        row = [InlineKeyboardButton(text=slot['time'], callback_data=f"time_{slot['id']}") for slot in pair]
        builder.row(*row)
    builder.row(
        InlineKeyboardButton(text="Назад", callback_data="back_to_dates"),
        InlineKeyboardButton(text="Отменить", callback_data="cancel_booking"),
    )
    return builder.as_markup()


def get_confirmation_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="Подтвердить запись", callback_data="confirm_booking"))
    builder.row(InlineKeyboardButton(text="Отменить", callback_data="cancel_booking"))
    return builder.as_markup()


def get_cancel_booking_keyboard(has_booking: bool = True) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if has_booking:
        builder.row(InlineKeyboardButton(text="Отменить мою запись", callback_data="cancel_my_booking"))
    builder.row(InlineKeyboardButton(text="В главное меню", callback_data="back_to_main"))
    return builder.as_markup()


def get_prices_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="Записаться", callback_data="book"),
        InlineKeyboardButton(text="В меню", callback_data="back_to_main"),
    )
    return builder.as_markup()


def get_portfolio_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="Смотреть портфолио", url=config.PORTFOLIO_LINK))
    builder.row(InlineKeyboardButton(text="В меню", callback_data="back_to_main"))
    return builder.as_markup()


def get_subscription_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="Подписаться", url=config.CHANNEL_LINK))
    builder.row(InlineKeyboardButton(text="Проверить подписку", callback_data="check_subscription"))
    return builder.as_markup()


def get_about_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="Как добраться", callback_data="location"),
        InlineKeyboardButton(text="Правила", callback_data="rules"),
    )
    builder.row(
        InlineKeyboardButton(text="Отзывы", callback_data="reviews"),
        InlineKeyboardButton(text="В меню", callback_data="back_to_main"),
    )
    return builder.as_markup()


def get_contacts_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="Telegram", url="https://t.me/crystallashes"),
        InlineKeyboardButton(text="WhatsApp", url="https://wa.me/79998887766"),
    )
    builder.row(
        InlineKeyboardButton(text="Instagram", url="https://instagram.com/crystal.lashes"),
        InlineKeyboardButton(text="В меню", callback_data="back_to_main"),
    )
    return builder.as_markup()


def get_back_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="В главное меню", callback_data="back_to_main"))
    return builder.as_markup()
