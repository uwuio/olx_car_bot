"""
services/notify_service.py — відправка красивих Telegram-карток.

Зберігає оригінальний card format + photo/text fallback.
"""

import asyncio
import logging
from typing import Optional

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from parsers.base import CarAd

logger = logging.getLogger(__name__)


def _build_caption(car: CarAd) -> str:
    """Формує HTML текст картки оголошення."""
    lines = [f"🚗 <b>{car.title}</b>"]

    if car.params:
        lines.append(f"📋 <i>{car.params}</i>")

    lines.append("")
    lines.append(f"💰 <b>{car.price}</b>")

    if car.location:
        lines.append(f"📍 {car.location}")

    if car.time_str:
        lines.append(f"🕐 {car.time_str}")

    return "\n".join(lines)


def _build_keyboard(car: CarAd) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[
            InlineKeyboardButton(
                text="🔗 Відкрити оголошення",
                url=car.url
            )
        ]]
    )


async def send_car_notification(
    bot: Bot,
    chat_id: int,
    car: CarAd,
    retries: int = 3,
) -> bool:
    """
    Відправляє карточку авто у Telegram.
    Спочатку фото + caption, якщо не вийде — text fallback.
    При TelegramAPIError: exponential backoff, до `retries` спроб.
    Повертає True при успіху.
    """
    caption = _build_caption(car)
    keyboard = _build_keyboard(car)

    for attempt in range(1, retries + 1):
        try:
            if car.photo:
                try:
                    logger.debug("📸 Відправляю фото: %s", car.photo[:80])
                    await bot.send_photo(
                        chat_id=chat_id,
                        photo=car.photo,
                        caption=caption,
                        parse_mode="HTML",
                        reply_markup=keyboard,
                    )
                except Exception as photo_err:
                    # Фото не завантажилось — text fallback
                    logger.warning("⚠️ Фото не завантажилось (%s), відправляю текст", str(photo_err)[:60])
                    await bot.send_message(
                        chat_id=chat_id,
                        text=caption,
                        parse_mode="HTML",
                        reply_markup=keyboard,
                        disable_web_page_preview=True,
                    )
            else:
                logger.debug("❌ Фото не знайдено, відправляю текст")
                await bot.send_message(
                    chat_id=chat_id,
                    text=caption,
                    parse_mode="HTML",
                    reply_markup=keyboard,
                    disable_web_page_preview=True,
                )

            logger.info("✓ SENT: %s | %s → tg=%d", car.title[:40], car.price, chat_id)
            return True

        except TelegramAPIError as e:
            if attempt < retries:
                wait = 2 ** attempt
                logger.warning("⚠️ Telegram attempt %d/%d: %s. Wait %ds", attempt, retries, e, wait)
                await asyncio.sleep(wait)
            else:
                logger.error("❌ Telegram failed: %s", e)
                return False

        except Exception as e:
            logger.error("❌ Unexpected error sending notification: %s", e)
            return False

    return False


async def send_batch(
    bot: Bot,
    chat_id: int,
    cars: list[CarAd],
    delay: float = 1.0,
) -> int:
    """
    Відправляє список карточок з паузою між ними.
    Повертає кількість успішно відправлених.
    """
    sent = 0
    for car in cars:
        ok = await send_car_notification(bot, chat_id, car)
        if ok:
            sent += 1
        await asyncio.sleep(delay)
    return sent
