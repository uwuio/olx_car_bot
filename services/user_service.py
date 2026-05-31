"""
services/user_service.py — CRUD для users та filters.

Кожен Telegram-користувач = один запис у users + один у filters.
Підписка (enabled) теж зберігається тут.
"""

import logging
from dataclasses import dataclass
from typing import Optional

from database.db import get_db

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────
# DATA CLASSES
# ─────────────────────────────────────────────

@dataclass
class UserFilter:
    user_id:    int
    city_label: str = "Львів"
    city_slug:  str = "lv"
    price_from: int = 0
    price_to:   int = 0
    brand:      str = ""
    fuel:       str = ""
    gearbox:    str = ""
    year_from:  int = 0
    year_to:    int = 0
    enabled:    bool = True


# ─────────────────────────────────────────────
# USERS
# ─────────────────────────────────────────────

async def get_or_create_user(
    telegram_id: int,
    username: Optional[str] = None,
    first_name: Optional[str] = None,
) -> int:
    """
    Повертає internal user.id.
    Якщо користувач новий — створює запис + дефолтні фільтри.
    """
    async with get_db() as conn:
        row = await conn.execute(
            "SELECT id FROM users WHERE telegram_id = ?",
            (telegram_id,)
        )
        user = await row.fetchone()

        if user:
            return user["id"]

        # Новий користувач
        cur = await conn.execute(
            "INSERT INTO users(telegram_id, username, first_name) "
            "VALUES (?, ?, ?)",
            (telegram_id, username, first_name)
        )
        user_id = cur.lastrowid

        # Дефолтні фільтри
        await conn.execute(
            "INSERT INTO filters(user_id) VALUES (?)",
            (user_id,)
        )
        await conn.commit()

        logger.info("👤 Новий користувач: %s (tg=%d)", first_name, telegram_id)
        return user_id


async def get_user_id(telegram_id: int) -> Optional[int]:
    async with get_db() as conn:
        row = await (await conn.execute(
            "SELECT id FROM users WHERE telegram_id = ?", (telegram_id,)
        )).fetchone()
        return row["id"] if row else None


# ─────────────────────────────────────────────
# FILTERS
# ─────────────────────────────────────────────

async def get_filter(telegram_id: int) -> Optional[UserFilter]:
    """Повертає UserFilter для Telegram-юзера або None."""
    async with get_db() as conn:
        row = await (await conn.execute(
            """
            SELECT f.*
            FROM filters f
            JOIN users u ON u.id = f.user_id
            WHERE u.telegram_id = ?
            """,
            (telegram_id,)
        )).fetchone()

        if not row:
            return None

        return UserFilter(
            user_id=row["user_id"],
            city_label=row["city_label"],
            city_slug=row["city_slug"],
            price_from=row["price_from"],
            price_to=row["price_to"],
            brand=row["brand"],
            fuel=row["fuel"],
            gearbox=row["gearbox"],
            year_from=row["year_from"],
            year_to=row["year_to"],
            enabled=bool(row["enabled"]),
        )


async def update_filter(telegram_id: int, **kwargs) -> None:
    """
    Оновлює довільні поля фільтра.
    Приклад: update_filter(tg_id, city_slug='kyiv', price_to=15000)
    """
    if not kwargs:
        return

    valid_fields = {
        "city_label", "city_slug", "price_from", "price_to",
        "brand", "fuel", "gearbox", "year_from", "year_to", "enabled"
    }
    safe_kwargs = {k: v for k, v in kwargs.items() if k in valid_fields}

    if not safe_kwargs:
        logger.warning("update_filter: no valid fields provided")
        return

    set_clause = ", ".join(f"{k} = ?" for k in safe_kwargs)
    values = list(safe_kwargs.values()) + [telegram_id]

    async with get_db() as conn:
        await conn.execute(
            f"""
            UPDATE filters
            SET {set_clause}
            WHERE user_id = (
                SELECT id FROM users WHERE telegram_id = ?
            )
            """,
            values
        )
        await conn.commit()


async def reset_filter(telegram_id: int) -> None:
    """Скидає фільтри до дефолту (місто залишається)."""
    async with get_db() as conn:
        await conn.execute(
            """
            UPDATE filters
            SET price_from=0, price_to=0, brand='',
                fuel='', gearbox='', year_from=0, year_to=0
            WHERE user_id = (
                SELECT id FROM users WHERE telegram_id = ?
            )
            """,
            (telegram_id,)
        )
        await conn.commit()


# ─────────────────────────────────────────────
# ACTIVE SUBSCRIPTIONS
# ─────────────────────────────────────────────

async def get_active_subscribers() -> list[dict]:
    """
    Повертає список dict {telegram_id, filter} для всіх
    користувачів з увімкненою підпискою.
    """
    async with get_db() as conn:
        rows = await (await conn.execute(
            """
            SELECT u.telegram_id, f.*
            FROM filters f
            JOIN users u ON u.id = f.user_id
            WHERE f.enabled = 1
            """
        )).fetchall()

        result = []
        for row in rows:
            result.append({
                "telegram_id": row["telegram_id"],
                "filter": UserFilter(
                    user_id=row["user_id"],
                    city_label=row["city_label"],
                    city_slug=row["city_slug"],
                    price_from=row["price_from"],
                    price_to=row["price_to"],
                    brand=row["brand"],
                    fuel=row["fuel"],
                    gearbox=row["gearbox"],
                    year_from=row["year_from"],
                    year_to=row["year_to"],
                    enabled=bool(row["enabled"]),
                )
            })
        return result
