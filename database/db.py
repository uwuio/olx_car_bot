"""
database/db.py — aiosqlite connection та ініціалізація схеми.

Використання:
    from database.db import get_db, init_db

    await init_db()                  # при старті
    async with get_db() as conn:     # у будь-якому місці
        await conn.execute(...)
"""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

import aiosqlite

from config import DB_PATH

logger = logging.getLogger(__name__)


@asynccontextmanager
async def get_db():
    """Async context manager що повертає підключення до SQLite."""
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    async with aiosqlite.connect(DB_PATH) as conn:
        conn.row_factory = aiosqlite.Row
        await conn.execute("PRAGMA journal_mode=WAL")
        await conn.execute("PRAGMA foreign_keys=ON")
        yield conn


async def init_db() -> None:
    """Створює всі таблиці якщо не існують."""
    async with get_db() as conn:
        await conn.executescript(SCHEMA_SQL)
        await conn.commit()
    logger.info("✓ БД ініціалізовано: %s", DB_PATH)


# ─────────────────────────────────────────────
# SCHEMA
# ─────────────────────────────────────────────

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    telegram_id INTEGER UNIQUE NOT NULL,
    username    TEXT,
    first_name  TEXT,
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS filters (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER UNIQUE NOT NULL
                    REFERENCES users(id) ON DELETE CASCADE,
    city_label  TEXT NOT NULL DEFAULT 'Львів',
    city_slug   TEXT NOT NULL DEFAULT 'lv',
    price_from  INTEGER NOT NULL DEFAULT 0,
    price_to    INTEGER NOT NULL DEFAULT 0,
    brand       TEXT NOT NULL DEFAULT '',
    fuel        TEXT NOT NULL DEFAULT '',
    gearbox     TEXT NOT NULL DEFAULT '',
    year_from   INTEGER NOT NULL DEFAULT 0,
    year_to     INTEGER NOT NULL DEFAULT 0,
    enabled     INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS seen_ads (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id  INTEGER NOT NULL
                 REFERENCES users(id) ON DELETE CASCADE,
    ad_id    TEXT NOT NULL,
    seen_at  TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(user_id, ad_id)
);

CREATE INDEX IF NOT EXISTS idx_seen_ads_user
    ON seen_ads(user_id);

CREATE TABLE IF NOT EXISTS parser_state (
    id        INTEGER PRIMARY KEY CHECK (id = 1),
    last_run  TEXT,
    status    TEXT NOT NULL DEFAULT 'idle'
);

INSERT OR IGNORE INTO parser_state(id, status)
    VALUES (1, 'idle');
"""
