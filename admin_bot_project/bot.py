"""
Standalone admin bot.
Run:
  ..\venv\Scripts\python.exe bot.py
"""

import asyncio
import logging

from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

import config
import database

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

dp = Dispatcher()


def _support_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="Написать поддержке", url="https://t.me/s4toshi11")]]
    )


@dp.message(CommandStart())
async def start_admin(message: Message):
    if message.from_user.id != config.ADMIN_BOT_OWNER_ID:
        await message.answer("Этот бот доступен только владельцу.")
        return
    await message.answer("✅ Админ-бот активен. Сюда приходят заявки и заказы.")


@dp.callback_query(F.data.startswith("adm_pay_approve_"))
async def approve_payment(callback: CallbackQuery):
    if callback.from_user.id != config.ADMIN_BOT_OWNER_ID:
        await callback.answer("Нет доступа", show_alert=True)
        return
    payment_id = callback.data.replace("adm_pay_approve_", "")
    payload = database.get_payment_request(payment_id)
    if not payload:
        await callback.answer("Заявка не найдена", show_alert=True)
        return
    if payload["status"] != "pending":
        await callback.answer("Заявка уже обработана", show_alert=True)
        return

    database.update_payment_request_status(payment_id, "approved")
    main_bot = Bot(token=config.MAIN_BOT_TOKEN, parse_mode=ParseMode.HTML)
    try:
        last_error = None
        for _ in range(3):
            try:
                await main_bot.send_message(
                    payload["user_id"],
                    "✅ Ваша оплата одобрена.\nОжидайте сообщение менеджера или напишите самостоятельно.",
                    reply_markup=_support_keyboard(),
                )
                last_error = None
                break
            except Exception as e:
                last_error = e
                await asyncio.sleep(1.2)
        if last_error:
            raise last_error
    except Exception as e:
        await callback.answer("Одобрено, но клиенту не отправилось", show_alert=True)
        await callback.message.answer(f"Ошибка отправки клиенту: {e}")
    finally:
        await main_bot.session.close()
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.answer("Оплата одобрена")


@dp.callback_query(F.data.startswith("adm_pay_reject_"))
async def reject_payment(callback: CallbackQuery):
    if callback.from_user.id != config.ADMIN_BOT_OWNER_ID:
        await callback.answer("Нет доступа", show_alert=True)
        return
    payment_id = callback.data.replace("adm_pay_reject_", "")
    payload = database.get_payment_request(payment_id)
    if not payload:
        await callback.answer("Заявка не найдена", show_alert=True)
        return
    if payload["status"] != "pending":
        await callback.answer("Заявка уже обработана", show_alert=True)
        return

    database.update_payment_request_status(payment_id, "rejected")
    main_bot = Bot(token=config.MAIN_BOT_TOKEN, parse_mode=ParseMode.HTML)
    try:
        last_error = None
        for _ in range(3):
            try:
                await main_bot.send_message(
                    payload["user_id"],
                    "❌ Оплата отклонена. Проверьте данные перевода и попробуйте снова.",
                    reply_markup=_support_keyboard(),
                )
                last_error = None
                break
            except Exception as e:
                last_error = e
                await asyncio.sleep(1.2)
        if last_error:
            raise last_error
    except Exception as e:
        await callback.answer("Отклонено, но клиенту не отправилось", show_alert=True)
        await callback.message.answer(f"Ошибка отправки клиенту: {e}")
    finally:
        await main_bot.session.close()
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.answer("Оплата отклонена")


@dp.message(F.text == "/ping")
async def ping(message: Message):
    if message.from_user.id != config.ADMIN_BOT_OWNER_ID:
        return
    await message.answer("✅ Админ-бот онлайн и принимает заявки.")


async def main():
    bot = Bot(token=config.ADMIN_BOT_TOKEN, parse_mode=ParseMode.HTML)
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot, skip_updates=True)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Admin bot stopped")
