"""
Shared notification helpers for separate admin bot.
"""

from aiogram import Bot
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
import asyncio

import config

_admin_bot: Bot | None = None


def _admin_keyboard(payment_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Одобрить", callback_data=f"adm_pay_approve_{payment_id}"),
                InlineKeyboardButton(text="❌ Отклонить", callback_data=f"adm_pay_reject_{payment_id}")
            ]
        ]
    )


def get_admin_bot() -> Bot:
    global _admin_bot
    if _admin_bot is None:
        _admin_bot = Bot(token=config.ADMIN_BOT_TOKEN)
    return _admin_bot


async def send_payment_request_to_admin_bot(
    payment_id: str,
    user_id: int,
    amount: int,
    phone: str,
    note: str,
    username: str | None = None,
    screenshot_url: str | None = None
) -> None:
    bot = get_admin_bot()
    username_text = f"@{username}" if username else "без username"
    text = (
        "💳 <b>Новая заявка на оплату</b>\n\n"
        f"ID: <code>{payment_id}</code>\n"
        f"User ID: <code>{user_id}</code>\n"
        f"User: {username_text}\n"
        f"<a href=\"tg://user?id={user_id}\">Написать клиенту</a>\n"
        f"Сумма: <b>{amount} ₽</b>\n"
        f"Телефон: <code>{phone or '—'}</code>\n"
        f"Комментарий: {note or '—'}"
    )
    last_error = None
    for _ in range(3):
        try:
            if screenshot_url:
                await bot.send_photo(
                    chat_id=config.ADMIN_BOT_OWNER_ID,
                    photo=screenshot_url,
                    caption=text,
                    parse_mode="HTML",
                    reply_markup=_admin_keyboard(payment_id),
                )
            else:
                await bot.send_message(
                    chat_id=config.ADMIN_BOT_OWNER_ID,
                    text=text + "\nСкрин: не приложен",
                    parse_mode="HTML",
                    reply_markup=_admin_keyboard(payment_id),
                )
            last_error = None
            break
        except Exception as e:
            last_error = e
            await asyncio.sleep(1.2)
    if last_error:
        raise last_error

    # Confirm delivery to ensure exception is raised early if token/chat invalid
    me = await bot.get_me()
    if not me:
        raise RuntimeError("Admin bot delivery check failed")


async def send_booking_to_admin_bot(text: str) -> None:
    bot = get_admin_bot()
    last_error = None
    for _ in range(3):
        try:
            await bot.send_message(config.ADMIN_BOT_OWNER_ID, text, parse_mode="HTML")
            last_error = None
            break
        except Exception as e:
            last_error = e
            await asyncio.sleep(1.2)
    if last_error:
        raise last_error
