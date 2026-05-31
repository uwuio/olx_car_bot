"""
handlers/start.py — /start команда та головне меню.
"""

import logging

from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery

from keyboards.inline import main_menu
from services.user_service import get_or_create_user, get_filter

logger = logging.getLogger(__name__)
router = Router()


async def _show_menu(target, user_id: int, telegram_id: int, text: str = None):
    """Надсилає або редагує повідомлення з головним меню."""
    f = await get_filter(telegram_id)
    subscribed = f.enabled if f else False

    msg_text = text or (
        "🚗 <b>OLX Car Monitor</b>\n\n"
        "Оберіть фільтри та увімкніть сповіщення.\n"
        "Бот надсилатиме <b>лише нові</b> оголошення."
    )

    kb = main_menu(subscribed=subscribed)

    if isinstance(target, CallbackQuery):
        try:
            await target.message.edit_text(
                msg_text, parse_mode="HTML", reply_markup=kb
            )
        except Exception:
            await target.message.answer(
                msg_text, parse_mode="HTML", reply_markup=kb
            )
        await target.answer()
    else:
        await target.answer(msg_text, parse_mode="HTML", reply_markup=kb)


@router.message(CommandStart())
async def cmd_start(message: Message):
    user_id = await get_or_create_user(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
    )
    await _show_menu(message, user_id, message.from_user.id)


@router.callback_query(lambda c: c.data == "menu:back")
async def cb_menu_back(call: CallbackQuery):
    await _show_menu(call, None, call.from_user.id)
