"""
handlers/filters.py — обробники всіх фільтрів (місто, ціна, марка, паливо, КПП, рік).

Підтримує:
  - preset-вибір через inline кнопки
  - custom-введення через текстове повідомлення (FSM-like через state dict)
  - збереження у DB через user_service.update_filter
"""

import logging
from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import CallbackQuery, Message

from config import CITIES
from keyboards.inline import (
    city_keyboard, price_keyboard, brand_keyboard,
    fuel_keyboard, gearbox_keyboard, year_keyboard,
    back_to_menu, confirm_reset_keyboard, main_menu,
)
from services.user_service import update_filter, reset_filter, get_filter, get_or_create_user

logger = logging.getLogger(__name__)
router = Router()

# Простий in-memory стейт для custom-введення
# {telegram_id: "awaiting_brand" | "awaiting_price" | "awaiting_year"}
_pending: dict[int, str] = {}


# ─────────────────────────────────────────────
# ВІДКРИТТЯ ПІДМЕНЮ
# ─────────────────────────────────────────────

@router.callback_query(F.data == "menu:city")
async def open_city(call: CallbackQuery):
    await call.message.edit_text(
        "📍 <b>Оберіть місто:</b>",
        parse_mode="HTML",
        reply_markup=city_keyboard()
    )
    await call.answer()


@router.callback_query(F.data == "menu:price")
async def open_price(call: CallbackQuery):
    await call.message.edit_text(
        "💰 <b>Оберіть ціновий діапазон ($):</b>",
        parse_mode="HTML",
        reply_markup=price_keyboard()
    )
    await call.answer()


@router.callback_query(F.data == "menu:brand")
async def open_brand(call: CallbackQuery):
    await call.message.edit_text(
        "🏷 <b>Оберіть марку:</b>",
        parse_mode="HTML",
        reply_markup=brand_keyboard()
    )
    await call.answer()


@router.callback_query(F.data == "menu:fuel")
async def open_fuel(call: CallbackQuery):
    await call.message.edit_text(
        "⛽ <b>Тип палива:</b>",
        parse_mode="HTML",
        reply_markup=fuel_keyboard()
    )
    await call.answer()


@router.callback_query(F.data == "menu:gearbox")
async def open_gearbox(call: CallbackQuery):
    await call.message.edit_text(
        "⚙️ <b>Коробка передач:</b>",
        parse_mode="HTML",
        reply_markup=gearbox_keyboard()
    )
    await call.answer()


@router.callback_query(F.data == "menu:year")
async def open_year(call: CallbackQuery):
    await call.message.edit_text(
        "📅 <b>Рік випуску:</b>",
        parse_mode="HTML",
        reply_markup=year_keyboard()
    )
    await call.answer()


# ─────────────────────────────────────────────
# ЗБЕРЕЖЕННЯ ВИБОРУ
# ─────────────────────────────────────────────

@router.callback_query(F.data.startswith("city:"))
async def set_city(call: CallbackQuery):
    slug = call.data.split(":")[1]
    city_data = CITIES.get(slug)
    if not city_data:
        await call.answer("❌ Невідоме місто")
        return

    label, _ = city_data
    await update_filter(call.from_user.id, city_label=label, city_slug=slug)
    await call.answer(f"✅ Місто: {label}", show_alert=False)

    await call.message.edit_text(
        f"✅ Місто встановлено: <b>{label}</b>",
        parse_mode="HTML",
        reply_markup=back_to_menu()
    )


@router.callback_query(F.data.startswith("price:"))
async def set_price(call: CallbackQuery):
    parts = call.data.split(":")
    if parts[1] == "custom":
        _pending[call.from_user.id] = "awaiting_price"
        await call.message.edit_text(
            "✏️ Введіть діапазон ціни у форматі:\n"
            "<code>5000 15000</code>  (від $ до $)\n"
            "або тільки максимум: <code>10000</code>",
            parse_mode="HTML",
            reply_markup=back_to_menu()
        )
        await call.answer()
        return

    price_from = int(parts[1])
    price_to   = int(parts[2])
    await update_filter(call.from_user.id, price_from=price_from, price_to=price_to)

    label = f"${price_from}–${price_to}" if price_to else "будь-яка"
    await call.answer(f"✅ Ціна: {label}", show_alert=False)
    await call.message.edit_text(
        f"✅ Ціна встановлена: <b>{label}</b>",
        parse_mode="HTML",
        reply_markup=back_to_menu()
    )


@router.callback_query(F.data.startswith("brand:"))
async def set_brand(call: CallbackQuery):
    value = call.data.split(":", 1)[1]
    if value == "custom":
        _pending[call.from_user.id] = "awaiting_brand"
        await call.message.edit_text(
            "✏️ Введіть марку автомобіля (наприклад: <code>Peugeot</code>):",
            parse_mode="HTML",
            reply_markup=back_to_menu()
        )
        await call.answer()
        return

    brand = "" if value == "any" else value
    await update_filter(call.from_user.id, brand=brand)
    label = brand or "будь-яка"
    await call.answer(f"✅ Марка: {label}")
    await call.message.edit_text(
        f"✅ Марка: <b>{label}</b>",
        parse_mode="HTML",
        reply_markup=back_to_menu()
    )


@router.callback_query(F.data.startswith("fuel:"))
async def set_fuel(call: CallbackQuery):
    value = call.data.split(":", 1)[1]
    fuel = "" if value == "any" else value
    await update_filter(call.from_user.id, fuel=fuel)
    label = fuel or "будь-яке"
    await call.answer(f"✅ Паливо: {label}")
    await call.message.edit_text(
        f"✅ Паливо: <b>{label}</b>",
        parse_mode="HTML",
        reply_markup=back_to_menu()
    )


@router.callback_query(F.data.startswith("gearbox:"))
async def set_gearbox(call: CallbackQuery):
    value = call.data.split(":", 1)[1]
    gearbox = "" if value == "any" else value
    await update_filter(call.from_user.id, gearbox=gearbox)
    label = gearbox or "будь-яка"
    await call.answer(f"✅ КПП: {label}")
    await call.message.edit_text(
        f"✅ КПП: <b>{label}</b>",
        parse_mode="HTML",
        reply_markup=back_to_menu()
    )


@router.callback_query(F.data.startswith("year:"))
async def set_year(call: CallbackQuery):
    parts = call.data.split(":")
    if parts[1] == "custom":
        _pending[call.from_user.id] = "awaiting_year"
        await call.message.edit_text(
            "✏️ Введіть діапазон років у форматі:\n"
            "<code>2015 2020</code>  або тільки від: <code>2018</code>",
            parse_mode="HTML",
            reply_markup=back_to_menu()
        )
        await call.answer()
        return

    year_from = int(parts[1])
    year_to   = int(parts[2])
    await update_filter(call.from_user.id, year_from=year_from, year_to=year_to)
    label = f"{year_from}–{year_to}" if year_to else (f"від {year_from}" if year_from else "будь-який")
    await call.answer(f"✅ Рік: {label}")
    await call.message.edit_text(
        f"✅ Рік: <b>{label}</b>",
        parse_mode="HTML",
        reply_markup=back_to_menu()
    )


# ─────────────────────────────────────────────
# МОЇ ФІЛЬТРИ
# ─────────────────────────────────────────────

@router.callback_query(F.data == "menu:myfilters")
async def show_my_filters(call: CallbackQuery):
    f = await get_filter(call.from_user.id)
    if not f:
        await call.answer("Помилка: зареєструйтесь через /start")
        return

    sub_status = "🟢 Увімкнені" if f.enabled else "🔴 Вимкнені"
    price_str = (
        f"${f.price_from}–${f.price_to}" if f.price_to
        else ("будь-яка" if not f.price_from else f"від ${f.price_from}")
    )
    year_str = (
        f"{f.year_from}–{f.year_to}" if f.year_to
        else (f"від {f.year_from}" if f.year_from else "будь-який")
    )

    text = (
        f"📋 <b>Ваші фільтри:</b>\n\n"
        f"📍 Місто: <b>{f.city_label}</b>\n"
        f"💰 Ціна: <b>{price_str}</b>\n"
        f"🏷 Марка: <b>{f.brand or 'будь-яка'}</b>\n"
        f"⛽ Паливо: <b>{f.fuel or 'будь-яке'}</b>\n"
        f"⚙️ КПП: <b>{f.gearbox or 'будь-яка'}</b>\n"
        f"📅 Рік: <b>{year_str}</b>\n\n"
        f"🔔 Сповіщення: {sub_status}"
    )

    await call.message.edit_text(text, parse_mode="HTML", reply_markup=back_to_menu())
    await call.answer()


# ─────────────────────────────────────────────
# СКИДАННЯ
# ─────────────────────────────────────────────

@router.callback_query(F.data == "menu:reset")
async def ask_reset(call: CallbackQuery):
    await call.message.edit_text(
        "♻️ Скинути всі фільтри до дефолту?",
        reply_markup=confirm_reset_keyboard()
    )
    await call.answer()


@router.callback_query(F.data == "reset:confirm")
async def do_reset(call: CallbackQuery):
    await reset_filter(call.from_user.id)
    await call.answer("✅ Фільтри скинуто", show_alert=True)
    f = await get_filter(call.from_user.id)
    await call.message.edit_text(
        "✅ Фільтри скинуто до дефолту.",
        reply_markup=main_menu(subscribed=f.enabled if f else False)
    )


# ─────────────────────────────────────────────
# ОБРОБКА КАСТОМНОГО ВВОДУ
# ─────────────────────────────────────────────

@router.message(F.text, ~F.text.startswith("/"))
async def handle_custom_input(message: Message):
    tg_id = message.from_user.id
    state = _pending.pop(tg_id, None)

    if not state:
        # Не чекаємо введення — ігноруємо (або можна показати /start)
        return

    text = message.text.strip()

    if state == "awaiting_brand":
        await update_filter(tg_id, brand=text)
        await message.answer(
            f"✅ Марка встановлена: <b>{text}</b>",
            parse_mode="HTML",
            reply_markup=back_to_menu()
        )

    elif state == "awaiting_price":
        parts = text.split()
        try:
            if len(parts) == 1:
                price_to = int(parts[0])
                await update_filter(tg_id, price_from=0, price_to=price_to)
                await message.answer(
                    f"✅ Ціна: до <b>${price_to}</b>",
                    parse_mode="HTML", reply_markup=back_to_menu()
                )
            elif len(parts) == 2:
                price_from, price_to = int(parts[0]), int(parts[1])
                await update_filter(tg_id, price_from=price_from, price_to=price_to)
                await message.answer(
                    f"✅ Ціна: <b>${price_from}–${price_to}</b>",
                    parse_mode="HTML", reply_markup=back_to_menu()
                )
            else:
                raise ValueError
        except ValueError:
            await message.answer("❌ Невірний формат. Спробуйте: <code>5000 15000</code>",
                                 parse_mode="HTML")

    elif state == "awaiting_year":
        parts = text.split()
        try:
            if len(parts) == 1:
                year_from = int(parts[0])
                await update_filter(tg_id, year_from=year_from, year_to=0)
                await message.answer(
                    f"✅ Рік: від <b>{year_from}</b>",
                    parse_mode="HTML", reply_markup=back_to_menu()
                )
            elif len(parts) == 2:
                year_from, year_to = int(parts[0]), int(parts[1])
                await update_filter(tg_id, year_from=year_from, year_to=year_to)
                await message.answer(
                    f"✅ Рік: <b>{year_from}–{year_to}</b>",
                    parse_mode="HTML", reply_markup=back_to_menu()
                )
            else:
                raise ValueError
        except ValueError:
            await message.answer("❌ Невірний формат. Спробуйте: <code>2015 2020</code>",
                                 parse_mode="HTML")
