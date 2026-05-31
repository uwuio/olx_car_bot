"""
handlers/subscription.py — увімкнення/вимкнення підписки.
"""

import logging
from aiogram import Router, F
from aiogram.types import CallbackQuery

from keyboards.inline import main_menu
from services.user_service import update_filter, get_filter

logger = logging.getLogger(__name__)
router = Router()


@router.callback_query(F.data == "sub:on")
async def subscribe(call: CallbackQuery):
    await update_filter(call.from_user.id, enabled=1)
    await call.answer("🔔 Сповіщення увімкнено!", show_alert=True)
    await call.message.edit_reply_markup(reply_markup=main_menu(subscribed=True))


@router.callback_query(F.data == "sub:off")
async def unsubscribe(call: CallbackQuery):
    await update_filter(call.from_user.id, enabled=0)
    await call.answer("🔕 Сповіщення вимкнено", show_alert=True)
    await call.message.edit_reply_markup(reply_markup=main_menu(subscribed=False))
