"""
services/seen_service.py — per-user антидубль система.

Три шари захисту:
  1. SQLite seen_ads (restart-safe)
  2. in-memory runtime set (швидкість)
  3. INSERT OR IGNORE (race-condition safe)
"""

import logging
from database.db import get_db

logger = logging.getLogger(__name__)

# Runtime cache: {user_id: set(ad_id)}
_runtime_cache: dict[int, set[str]] = {}


async def load_seen(user_id: int) -> set[str]:
    """Завантажує seen_ads з DB у runtime cache."""
    async with get_db() as conn:
        rows = await (await conn.execute(
            "SELECT ad_id FROM seen_ads WHERE user_id = ?",
            (user_id,)
        )).fetchall()

    ids = {row["ad_id"] for row in rows}
    _runtime_cache[user_id] = ids
    return ids


async def is_seen(user_id: int, ad_id: str) -> bool:
    """True якщо це оголошення вже бачив цей юзер."""
    # Спочатку перевіряємо runtime cache
    if user_id in _runtime_cache:
        return ad_id in _runtime_cache[user_id]
    # Якщо cache не завантажений — завантажуємо
    seen = await load_seen(user_id)
    return ad_id in seen


async def mark_seen(user_id: int, ad_id: str) -> None:
    """Позначає оголошення як переглянуте (DB + cache)."""
    # Runtime cache
    if user_id not in _runtime_cache:
        _runtime_cache[user_id] = set()
    _runtime_cache[user_id].add(ad_id)

    # DB (INSERT OR IGNORE — безпечно при race condition)
    async with get_db() as conn:
        await conn.execute(
            "INSERT OR IGNORE INTO seen_ads(user_id, ad_id) VALUES (?, ?)",
            (user_id, ad_id)
        )
        await conn.commit()


async def filter_new_ads(user_id: int, ad_ids: list[str]) -> list[str]:
    """
    Повертає тільки ті ad_id яких ще не бачив user_id.
    Batch-операція для ефективності.
    """
    if user_id not in _runtime_cache:
        await load_seen(user_id)

    seen = _runtime_cache.get(user_id, set())
    return [aid for aid in ad_ids if aid not in seen]


async def cleanup_old_seen(user_id: int, keep_last: int = 5000) -> None:
    """
    Видаляє старі записи seen_ads щоб не розростати DB безмежно.
    Залишає keep_last найновіших.
    """
    async with get_db() as conn:
        await conn.execute(
            """
            DELETE FROM seen_ads
            WHERE user_id = ?
              AND id NOT IN (
                  SELECT id FROM seen_ads
                  WHERE user_id = ?
                  ORDER BY id DESC
                  LIMIT ?
              )
            """,
            (user_id, user_id, keep_last)
        )
        await conn.commit()

    # Оновлюємо runtime cache
    _runtime_cache.pop(user_id, None)
    await load_seen(user_id)
