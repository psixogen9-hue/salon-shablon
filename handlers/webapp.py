"""
Handlers for Telegram WebApp actions.
"""

import json
import time
from urllib.parse import urlparse

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton

import config
from database import db
from admin_notifier import send_payment_request_to_admin_bot

router = Router()


def _support_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Написать поддержке", url="https://t.me/s4toshi11")]
        ]
    )


def _public_base_url() -> str:
    parsed = urlparse(config.WEBAPP_URL)
    if parsed.scheme and parsed.netloc:
        return f"{parsed.scheme}://{parsed.netloc}"
    return config.WEBAPP_URL


def _compose_client_payment_text(payment_id: str, amount: int, created_at: str, visit_date: str, visit_time: str, order_items) -> str:
    planned_time = f"{visit_date} {visit_time}".strip() or "Не указано"
    if isinstance(order_items, list) and order_items:
        order_lines = "\n".join(
            f"- {str(it.get('name', 'Товар')).strip()} x {int(it.get('qty', 1) or 1)} шт"
            for it in order_items
        )
    else:
        order_lines = "- Не указано"
    return (
        f"Покупка №:  {payment_id}\n"
        f"Время покупки:  {created_at}\n"
        "Метод оплаты:  Перевод по СБП\n"
        f"Сумма заказа:  {amount} RUB\n"
        f"Оплачено:  {amount} ₽\n\n"
        "Статус оплаты:  Ожидание 🕘\n"
        f"Запланированное время :  {planned_time}\n\n"
        "Состав заказа:\n"
        f"{order_lines}"
    )


@router.message(Command("app"))
async def cmd_app(message: Message):
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📱 Открыть приложение", web_app={"url": config.WEBAPP_URL})]
        ]
    )
    await message.answer("Откройте приложение:", reply_markup=kb)


@router.message(F.web_app_data)
async def handle_webapp_data(message: Message):
    try:
        data = json.loads(message.web_app_data.data)
    except Exception:
        await message.answer("Ошибка данных приложения.")
        return

    action = data.get("action")
    if action != "payment_submitted":
        return

    payment_id = str(data.get("paymentId") or int(time.time()))
    user_id = int(data.get("userId") or message.from_user.id)
    amount = data.get("amount", 0)
    phone = data.get("phone", "")
    note = data.get("note", "")
    payer_name = data.get("payerName", "")
    visit_date = data.get("visitDate", "")
    visit_time = data.get("visitTime", "")
    order_items = data.get("orderItems", [])
    screenshot_url = data.get("screenshotUrl", "")
    if screenshot_url.startswith("/"):
        screenshot_url = f"{_public_base_url()}{screenshot_url}"

    note_full = note
    if payer_name:
        note_full += f" | Имя: {payer_name}"
    if visit_date and visit_time:
        note_full += f" | Визит: {visit_date} {visit_time}"

    db.create_payment_request(
        payment_id=payment_id,
        user_id=user_id,
        amount=int(amount or 0),
        phone=phone,
        note=note_full,
        screenshot_url=screenshot_url,
    )

    text = (
        "💳 <b>Новая заявка на оплату</b>\n\n"
        f"ID: <code>{payment_id}</code>\n"
        f"User ID: <code>{user_id}</code>\n"
        f"Сумма: <b>{amount} ₽</b>\n"
        f"Телефон: <code>{phone}</code>\n"
        f"Комментарий: {note or '—'}\n"
    )

    try:
        await send_payment_request_to_admin_bot(
            payment_id=payment_id,
            user_id=user_id,
            amount=int(amount or 0),
            phone=phone,
            note=note_full,
            username=message.from_user.username if message.from_user else None,
            screenshot_url=screenshot_url or None,
        )
    except Exception:
        await message.answer(
            "Платеж сохранен, но отправка в админ-бот не удалась. Напишите в поддержку.",
            reply_markup=_support_keyboard()
        )
        try:
            await message.bot.send_message(
                chat_id=user_id,
                text="Платеж сохранен, но доставка заявки в админ-бот временно недоступна. Поддержка уже нужна.",
                reply_markup=_support_keyboard(),
            )
        except Exception:
            pass
        return

    await message.answer("Платеж отправлен в админ-бот на проверку.")
    try:
        created_at = time.strftime("%d.%m.%Y %H:%M")
        client_text = _compose_client_payment_text(
            payment_id=payment_id,
            amount=int(amount or 0),
            created_at=created_at,
            visit_date=visit_date,
            visit_time=visit_time,
            order_items=order_items,
        )
        await message.bot.send_message(
            chat_id=user_id,
            text=client_text,
            reply_markup=_support_keyboard(),
        )
    except Exception:
        pass
