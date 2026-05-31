"""
main.py — точка входу OLX Car Monitor Bot.

Запуск:
    python main.py

Порядок ініціалізації:
  1. Logging
  2. DB init
  3. aiogram Dispatcher + handlers
  4. OLXScheduler (у фоновому task)
  5. Polling
"""

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import TELEGRAM_TOKEN
from database.db import init_db
from handlers import start, filters, subscription
from services.scheduler import OLXScheduler
from utils.logger import setup_logging


async def main() -> None:
    # 1. Logging
    setup_logging()
    logger = logging.getLogger("olx_bot")
    logger.info("=" * 60)
    logger.info("🚗  OLX Car Monitor Bot запускається...")
    logger.info("=" * 60)

    # 2. DB
    await init_db()

    # 3. Bot + Dispatcher
    bot = Bot(
        token=TELEGRAM_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    dp = Dispatcher()

    # Реєструємо routers (порядок важливий! /start та callback-ії ловяться ПЕРШИМИ)
    # потім фільтри з @router.message(F.text) — на останок
    dp.include_router(start.router)
    dp.include_router(subscription.router)
    dp.include_router(filters.router)

    # 4. Scheduler у фоновому task
    scheduler = OLXScheduler(bot=bot)

    async def on_startup():
        await scheduler.start()
        logger.info("✅ Бот готовий до роботи")

    async def on_shutdown():
        await scheduler.stop()
        logger.info("👋 Бот зупинено")

    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    # 5. Polling
    try:
        await dp.start_polling(bot, allowed_updates=["message", "callback_query"])
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logging.getLogger("olx_bot").info("⏹ Завершено вручну")
