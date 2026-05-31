"""
utils/logger.py — централізоване налаштування логування.
Виклик setup_logging() має бути першим у main.py.
"""

import logging
import sys
from pathlib import Path

from config import LOG_FILE, LOG_LEVEL


def setup_logging() -> logging.Logger:
    """Налаштовує root logger: console + rotating file."""

    Path(LOG_FILE).parent.mkdir(parents=True, exist_ok=True)

    fmt = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    datefmt = "%Y-%m-%d %H:%M:%S"

    # Console handler з UTF-8 для підтримки емодзі на Windows
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(logging.Formatter(fmt, datefmt))
    console_handler.stream.reconfigure(encoding='utf-8')

    logging.basicConfig(
        level=getattr(logging, LOG_LEVEL.upper(), logging.INFO),
        format=fmt,
        datefmt=datefmt,
        handlers=[
            console_handler,
            logging.FileHandler(LOG_FILE, encoding="utf-8"),
        ],
    )

    # Приглушуємо надмірно балакучі бібліотеки
    for noisy in ("selenium", "urllib3", "httpx", "asyncio"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    return logging.getLogger("olx_bot")
