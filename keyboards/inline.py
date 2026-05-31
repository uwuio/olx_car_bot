"""
keyboards/inline.py — фабрики InlineKeyboard для всього Telegram UI.

Всі keyboard-об'єкти будуються тут і тільки тут.
"""

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from config import CITIES, FUEL_OPTIONS, GEARBOX_OPTIONS, POPULAR_BRANDS


# ─────────────────────────────────────────────
# ГОЛОВНЕ МЕНЮ
# ─────────────────────────────────────────────

def main_menu(subscribed: bool = False) -> InlineKeyboardMarkup:
    sub_text = "🔔 Вимкнути сповіщення" if subscribed else "🔔 Увімкнути сповіщення"
    sub_data = "sub:off" if subscribed else "sub:on"

    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📍 Місто",   callback_data="menu:city"),
            InlineKeyboardButton(text="💰 Ціна",    callback_data="menu:price"),
        ],
        [
            InlineKeyboardButton(text="🏷 Марка",   callback_data="menu:brand"),
            InlineKeyboardButton(text="⚙️ КПП",     callback_data="menu:gearbox"),
        ],
        [
            InlineKeyboardButton(text="⛽ Паливо",  callback_data="menu:fuel"),
            InlineKeyboardButton(text="📅 Рік",     callback_data="menu:year"),
        ],
        [
            InlineKeyboardButton(text=sub_text,     callback_data=sub_data),
        ],
        [
            InlineKeyboardButton(text="📋 Мої фільтри", callback_data="menu:myfilters"),
            InlineKeyboardButton(text="♻️ Скинути",      callback_data="menu:reset"),
        ],
    ])


# ─────────────────────────────────────────────
# ВИБІР МІСТА
# ─────────────────────────────────────────────

def city_keyboard() -> InlineKeyboardMarkup:
    buttons = []
    items = list(CITIES.items())

    # По 2 міста в рядку
    for i in range(0, len(items), 2):
        row = []
        for slug, (label, _) in items[i:i+2]:
            row.append(
                InlineKeyboardButton(
                    text=f"📍 {label}",
                    callback_data=f"city:{slug}"
                )
            )
        buttons.append(row)

    buttons.append([back_btn("menu:back")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


# ─────────────────────────────────────────────
# ВИБІР ЦІНИ
# ─────────────────────────────────────────────

PRICE_PRESETS = [
    ("до $3 000",   0, 3000),
    ("до $5 000",   0, 5000),
    ("до $7 000",   0, 7000),
    ("до $10 000",  0, 10000),
    ("до $15 000",  0, 15000),
    ("до $20 000",  0, 20000),
    ("до $30 000",  0, 30000),
    ("Будь-яка",    0, 0),
]


def price_keyboard() -> InlineKeyboardMarkup:
    buttons = []
    for i in range(0, len(PRICE_PRESETS), 2):
        row = []
        for label, pfrom, pto in PRICE_PRESETS[i:i+2]:
            row.append(InlineKeyboardButton(
                text=label,
                callback_data=f"price:{pfrom}:{pto}"
            ))
        buttons.append(row)

    buttons.append([
        InlineKeyboardButton(text="✏️ Свій діапазон", callback_data="price:custom")
    ])
    buttons.append([back_btn("menu:back")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


# ─────────────────────────────────────────────
# МАРКА
# ─────────────────────────────────────────────

def brand_keyboard() -> InlineKeyboardMarkup:
    buttons = []
    for i in range(0, len(POPULAR_BRANDS), 3):
        row = [
            InlineKeyboardButton(text=b, callback_data=f"brand:{b}")
            for b in POPULAR_BRANDS[i:i+3]
        ]
        buttons.append(row)

    buttons.append([
        InlineKeyboardButton(text="✏️ Інша марка", callback_data="brand:custom"),
        InlineKeyboardButton(text="❌ Будь-яка",   callback_data="brand:any"),
    ])
    buttons.append([back_btn("menu:back")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


# ─────────────────────────────────────────────
# ПАЛИВО
# ─────────────────────────────────────────────

def fuel_keyboard() -> InlineKeyboardMarkup:
    buttons = [
        [
            InlineKeyboardButton(text=label, callback_data=f"fuel:{key}")
            for key, label in list(FUEL_OPTIONS.items())[:2]
        ],
        [
            InlineKeyboardButton(text=label, callback_data=f"fuel:{key}")
            for key, label in list(FUEL_OPTIONS.items())[2:]
        ],
        [
            InlineKeyboardButton(text="❌ Будь-яке", callback_data="fuel:any"),
        ],
        [back_btn("menu:back")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


# ─────────────────────────────────────────────
# КПП
# ─────────────────────────────────────────────

def gearbox_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text=label, callback_data=f"gearbox:{key}"
            )
            for key, label in GEARBOX_OPTIONS.items()
        ],
        [
            InlineKeyboardButton(text="❌ Будь-яка", callback_data="gearbox:any"),
        ],
        [back_btn("menu:back")],
    ])


# ─────────────────────────────────────────────
# РІК
# ─────────────────────────────────────────────

YEAR_PRESETS = [
    ("від 2015", 2015, 0),
    ("від 2017", 2017, 0),
    ("від 2019", 2019, 0),
    ("від 2020", 2020, 0),
    ("від 2022", 2022, 0),
    ("Будь-який", 0, 0),
]


def year_keyboard() -> InlineKeyboardMarkup:
    buttons = []
    for i in range(0, len(YEAR_PRESETS), 2):
        row = [
            InlineKeyboardButton(
                text=label,
                callback_data=f"year:{yf}:{yt}"
            )
            for label, yf, yt in YEAR_PRESETS[i:i+2]
        ]
        buttons.append(row)

    buttons.append([
        InlineKeyboardButton(text="✏️ Свій діапазон", callback_data="year:custom"),
    ])
    buttons.append([back_btn("menu:back")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


# ─────────────────────────────────────────────
# ПІДТВЕРДЖЕННЯ СКИДАННЯ
# ─────────────────────────────────────────────

def confirm_reset_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Так, скинути", callback_data="reset:confirm"),
            InlineKeyboardButton(text="❌ Скасувати",   callback_data="menu:back"),
        ]
    ])


# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────

def back_btn(callback: str = "menu:back") -> InlineKeyboardButton:
    return InlineKeyboardButton(text="◀️ Назад", callback_data=callback)


def back_to_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [back_btn("menu:back")]
    ])
