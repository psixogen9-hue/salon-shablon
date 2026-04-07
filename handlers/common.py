"""
Общие обработчики (старт, меню, проверка подписки)
"""

from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.types import FSInputFile

import config
from database import db
from keyboards import (
    get_main_menu,
    get_orders_keyboard,
    get_order_detail_keyboard,
)

router = Router()

async def _edit_message(callback: CallbackQuery, text: str, reply_markup, parse_mode: str | None = None):
    """
    Фото используется только для /start.
    Если нажали кнопку под фото-сообщением — удаляем его и отправляем обычный текст.
    """
    msg = callback.message
    if not msg:
        return
    if getattr(msg, "photo", None):
        try:
            await msg.delete()
        except Exception:
            pass
        await callback.bot.send_message(
            chat_id=callback.from_user.id,
            text=text,
            reply_markup=reply_markup,
            parse_mode=parse_mode,
        )
    else:
        await msg.edit_text(text=text, reply_markup=reply_markup, parse_mode=parse_mode)


def _fmt_dt_ru(created_at: str) -> str:
    # created_at: "YYYY-MM-DD HH:MM:SS"
    try:
        from datetime import datetime
        dt = datetime.strptime(created_at, "%Y-%m-%d %H:%M:%S")
        months = ["янв", "фев", "мар", "апр", "май", "июн", "июл", "авг", "сен", "окт", "ноя", "дек"]
        return f"{dt.day:02d} {months[dt.month-1]} {dt.hour:02d}:{dt.minute:02d}"
    except Exception:
        return created_at or "—"


def _status_pretty(status: str) -> str:
    s = (status or "pending").lower().strip()
    if s == "approved":
        return "Одобрено ✅"
    if s == "rejected":
        return "Отклонено ❌"
    return "Ожидание 🕘"


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    """Старт: только главное меню как на скрине"""
    await state.clear()
    db.ensure_user(message.from_user.id)
    name = message.from_user.first_name or "друг"
    username = message.from_user.username or ""
    greet_user = f"@{username}" if username else name

    welcome_text = (
        f"Привет {greet_user}, рады тебя видеть!\n\n"
        "Твоя персональная скидка составляет 0, совершай покупки,\n"
        "чтобы увеличить её!\n\n"
        "Оформи заказ ✅\n"
        "Оставь свой отзыв ❤️ Нам будет приятно!"
    )

    try:
        photo = FSInputFile(config.START_PHOTO_PATH)
        await message.answer_photo(photo=photo, caption=welcome_text, reply_markup=get_main_menu())
    except Exception:
        await message.answer(text=welcome_text, reply_markup=get_main_menu())


@router.message(Command("menu"))
async def cmd_menu(message: Message, state: FSMContext):
    """Обработчик команды /menu"""
    await state.clear()
    await message.answer(text="Главное меню:", reply_markup=get_main_menu())


@router.callback_query(F.data == "back_to_main")
async def back_to_main(callback: CallbackQuery, state: FSMContext, bot: Bot):
    """Возврат в главное меню"""
    await callback.answer()
    await state.clear()
    await _edit_message(callback, "Главное меню:", get_main_menu())


@router.callback_query(F.data == "orders")
async def orders(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.clear()
    db.ensure_user(callback.from_user.id)
    orders_rows = db.get_user_orders(callback.from_user.id, limit=25)
    if not orders_rows:
        await _edit_message(callback, "История заказов 📦\n\nПока заказов нет.", get_orders_keyboard([]))
        return
    btns = []
    for o in orders_rows:
        btns.append({
            "id": int(o["id"]),
            "btn": f"№{o['id']} / {_fmt_dt_ru(o['created_at'])}"
        })
    await _edit_message(callback, "История заказов 📦", get_orders_keyboard(btns))


@router.callback_query(F.data.startswith("order_"))
async def order_details(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.clear()
    try:
        order_id = int(callback.data.replace("order_", ""))
    except Exception:
        await callback.answer("Ошибка заказа", show_alert=True)
        return
    order = db.get_user_order_by_id(callback.from_user.id, order_id)
    if not order:
        await callback.answer("Заказ не найден", show_alert=True)
        return
    items = order.get("order_items") or []
    if items:
        lines = "\n".join(f"{it.get('name','Товар')} x {int(it.get('qty',1) or 1)} шт" for it in items)
    else:
        lines = "Не указано"
    text = (
        f"Покупка №:  {order['id']}\n"
        f"Время покупки:  {_fmt_dt_ru(order.get('created_at',''))}\n"
        "Метод оплаты:  Перевод по СБП\n"
        f"Сумма заказа:  {order.get('amount',0)} RUB\n"
        f"Оплачено:  {order.get('amount',0)} ₽\n\n"
        f"Статус доставки:  {_status_pretty(order.get('status'))}\n"
        "Время доставки:  —\n\n"
        "Состав заказа:\n"
        f"{lines}"
    )
    await _edit_message(callback, text, get_order_detail_keyboard())


@router.callback_query(F.data == "profile")
async def profile(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.clear()
    db.ensure_user(callback.from_user.id)
    p = db.get_user_profile(callback.from_user.id)
    text = (
        "👤 Мой профиль\n\n"
        f"ID: {p['user_id']}\n"
        f"Баланс: {p['balance']:.2f} RUB\n"
        f"Персональная скидка: {p['discount']}%\n"
        f"Всего покупок: {p['purchases']} шт\n"
        f"Регистрация: {_fmt_dt_ru(p['created_at'])}"
    )
    await _edit_message(callback, text, get_orders_keyboard([]))
