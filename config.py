"""
config.py — централізована конфігурація бота.
Всі константи і ENV читаються тут і тільки тут.
"""

import os
import sys
from dotenv import load_dotenv

load_dotenv()

# ─────────────────────────────────────────────
# TELEGRAM
# ─────────────────────────────────────────────

TELEGRAM_TOKEN: str = os.getenv("TELEGRAM_TOKEN", "").strip()

if not TELEGRAM_TOKEN:
    print("❌ TELEGRAM_TOKEN не задано у .env")
    sys.exit(1)

# ─────────────────────────────────────────────
# БД
# ─────────────────────────────────────────────

DB_PATH: str = os.getenv("DB_PATH", "data/olx_cars.db")

# ─────────────────────────────────────────────
# ПАРСЕР / ПЛАНУВАЛЬНИК
# ─────────────────────────────────────────────

PARSER_TYPE: str = os.getenv("PARSER_TYPE", "selenium").lower()  # "http" або "selenium"
CHECK_INTERVAL: int = int(os.getenv("CHECK_INTERVAL", "120"))   # секунди
MAX_SEEN_PER_USER: int = 10_000   # ліміт seen_ads на юзера в DB

# ─────────────────────────────────────────────
# SELENIUM
# ─────────────────────────────────────────────

CHROME_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/148.0.0.0 Safari/537.36"
)

# Скільки секунд чекати завантаження сторінки
PAGE_WAIT_TIMEOUT: int = 25

# Кількість спроб при помилці Chrome-сесії
CHROME_RETRY_LIMIT: int = 3

# ─────────────────────────────────────────────
# OLX
# ─────────────────────────────────────────────

OLX_BASE = "https://www.olx.ua/uk/transport/legkovye-avtomobili"

# city slug → (label, OLX path segment)
CITIES: dict[str, tuple[str, str]] = {
    "lv":  ("Львів",    "lv"),
    "kyiv": ("Київ",    "kiev"),
    "odesa": ("Одеса",  "odessa"),
    "dnipro": ("Дніпро","dnepr"),
    "kharkiv": ("Харків","kharkov"),
    "zaporizhzhia": ("Запоріжжя", "zaporozhe"),
    "vinnytsia": ("Вінниця", "vinnitsa"),
    "poltava": ("Полтава", "poltava"),
    "cherkasy": ("Черкаси", "cherkasy"),
    "uzhhorod": ("Ужгород", "uzhgorod"),
}

# Ярлики фільтрів (для Telegram UI)
FUEL_OPTIONS: dict[str, str] = {
    "benzyn":  "⛽ Бензин",
    "dizel":   "🛢 Дизель",
    "gibrid":  "🔋 Гібрид",
    "elektro": "⚡ Електро",
}

GEARBOX_OPTIONS: dict[str, str] = {
    "avtomat":  "🤖 Автомат",
    "mehanika": "🔧 Механіка",
}

# Популярні марки для quick-select
POPULAR_BRANDS: list[str] = [
    "BMW", "Mercedes-Benz", "Audi", "Toyota", "Volkswagen",
    "Honda", "Hyundai", "Kia", "Skoda", "Ford",
    "Opel", "Renault", "Nissan", "Mazda", "Subaru",
]

# ─────────────────────────────────────────────
# ЛОГУВАННЯ
# ─────────────────────────────────────────────

LOG_FILE: str = os.getenv("LOG_FILE", "logs/olx_bot.log")
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
