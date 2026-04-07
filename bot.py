"""
Главный файл бота для записи на наращивание ресниц (маникюр)
Запуск: python bot.py
"""

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.enums import ParseMode
from aiogram.types import MenuButtonWebApp, WebAppInfo

import config
from database import db
from utils.scheduler import init_scheduler
from handlers import common

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def on_startup(bot: Bot):
    """Действия при запуске бота"""
    logger.info("Initializing database...")
    db.init_db()

    # Кнопка Mini App в поле ввода Telegram
    try:
        await bot.set_chat_menu_button(
            menu_button=MenuButtonWebApp(
                text="Каталог",
                web_app=WebAppInfo(url=config.WEBAPP_URL),
            )
        )
    except Exception as e:
        logger.warning(f"Failed to set web_app menu button: {e}")

    logger.info("Restoring reminders...")
    from utils.scheduler import scheduler
    if scheduler:
        await scheduler.restore_reminders()

    logger.info("Bot started!")


async def on_shutdown(bot: Bot):
    """Действия при остановке бота"""
    logger.info("Shutting down...")
    from utils.scheduler import scheduler
    if scheduler:
        scheduler.shutdown()


async def main():
    """Главная функция запуска бота"""
    # Проверка конфигурации
    if config.BOT_TOKEN == 'ВАШ_ТОКЕН_ЗДЕСЬ':
        logger.error("ERROR: BOT_TOKEN не настроен в config.py")
        return

    if config.ADMIN_ID == 'ВАШ_ID_ЗДЕСЬ':
        logger.error("ERROR: ADMIN_ID не настроен в config.py")
        return

    # Инициализация бота и диспетчера
    bot = Bot(token=config.BOT_TOKEN, parse_mode=ParseMode.HTML)
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)

    # Инициализация планировщика
    init_scheduler(bot)

    # Регистрация обработчиков
    dp.include_routers(
        common.router,
    )

    # Регистрация startup/shutdown
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    # Удаление вебхука и запуск polling
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot, skip_updates=True)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
