"""
services/scheduler.py — незалежний цикл моніторингу OLX.

Логіка планувальника відокремлена від парсера і бота.
Підтримує:
  - multi-user (кожен зі своїми фільтрами)
  - per-user seen_ads
  - auto-restart Chrome при падінні
  - configurable interval
"""

import asyncio
import logging
from datetime import datetime

from aiogram import Bot

from config import CHECK_INTERVAL, CHROME_RETRY_LIMIT, PARSER_TYPE
from database.db import get_db
from parsers.base import BaseParser
from parsers.selenium_parser import SeleniumParser
from parsers.http_parser import HttpParser
from services import user_service, seen_service, notify_service
from utils.olx_url_builder import build_olx_url

logger = logging.getLogger(__name__)


class OLXScheduler:
    """
    Основний моніторинговий цикл.

    Запуск: await scheduler.start()
    Зупинка: await scheduler.stop()
    """

    def __init__(self, bot: Bot) -> None:
        self.bot = bot
        
        # Вибираємо парсер на основі конфігурації
        if PARSER_TYPE == "http":
            try:
                self.parser: BaseParser = HttpParser()
                logger.info("🔧 Обрано парсер: HTTP (requests + BeautifulSoup)")
            except Exception as e:
                logger.warning("⚠️ HTTP парсер не доступний: %s, використовую Selenium", str(e)[:60])
                self.parser: BaseParser = SeleniumParser()
                logger.info("🔧 Обрано парсер: Selenium (за замовчуванням)")
        else:
            self.parser: BaseParser = SeleniumParser()
            logger.info("🔧 Обрано парсер: Selenium")
        
        self._running = False
        self._task: asyncio.Task | None = None

    # ─────────────────────────────────────────
    # PUBLIC API
    # ─────────────────────────────────────────

    async def start(self) -> None:
        if self._running:
            return
        self._running = True
        await self.parser.setup()
        self._task = asyncio.create_task(self._loop())
        logger.info("🚦 Scheduler запущено (інтервал %ds)", CHECK_INTERVAL)

    async def stop(self) -> None:
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        await self.parser.teardown()
        logger.info("⏹ Scheduler зупинено")

    # ─────────────────────────────────────────
    # MAIN LOOP
    # ─────────────────────────────────────────

    async def _loop(self) -> None:
        cycle = 0
        chrome_failures = 0

        while self._running:
            cycle += 1
            logger.info("🔄 ЦИКЛ #%d | %s", cycle, datetime.now().strftime("%H:%M:%S"))

            await self._update_parser_state("running")

            try:
                await self._run_cycle()
                chrome_failures = 0

            except RuntimeError as e:
                if "chrome_session_dead" in str(e):
                    chrome_failures += 1
                    logger.warning("⚠️ Chrome впав (спроба %d/%d)", chrome_failures, CHROME_RETRY_LIMIT)
                    if chrome_failures <= CHROME_RETRY_LIMIT:
                        await self.parser.restart()
                    else:
                        logger.error("❌ Chrome не відновлюється. Пауза 5хв...")
                        await asyncio.sleep(300)
                        chrome_failures = 0
                else:
                    logger.error("❌ Помилка циклу: %s", e, exc_info=True)

            except Exception as e:
                logger.error("❌ Непередбачена помилка: %s", e, exc_info=True)

            await self._update_parser_state("idle")
            logger.info("💤 Чекаю %ds...\n", CHECK_INTERVAL)
            await asyncio.sleep(CHECK_INTERVAL)

    async def _run_cycle(self) -> None:
        """Один цикл: отримуємо підписників → парсимо → надсилаємо."""
        subscribers = await user_service.get_active_subscribers()

        if not subscribers:
            logger.info("ℹ️ Активних підписників немає")
            return

        logger.info("👥 Підписників: %d", len(subscribers))

        # Групуємо юзерів за однаковими URL (щоб не парсити одне й те саме двічі)
        url_to_users: dict[str, list[dict]] = {}
        for sub in subscribers:
            f = sub["filter"]
            url = build_olx_url(
                city_slug=f.city_slug,
                price_from=f.price_from,
                price_to=f.price_to,
                brand=f.brand,
                fuel=f.fuel,
                gearbox=f.gearbox,
                year_from=f.year_from,
                year_to=f.year_to,
            )
            url_to_users.setdefault(url, []).append(sub)

        logger.info("🌐 Унікальних URL для парсингу: %d", len(url_to_users))

        for url, users in url_to_users.items():
            all_ads = await self.parser.fetch_ads(url)

            if not all_ads:
                continue

            # Відправляємо кожному підписнику тільки ті, яких він ще не бачив
            for sub in users:
                tg_id = sub["telegram_id"]
                user_id = sub["filter"].user_id

                new_ads = []
                for ad in all_ads:
                    if not await seen_service.is_seen(user_id, ad.ad_id):
                        new_ads.append(ad)
                        await seen_service.mark_seen(user_id, ad.ad_id)

                if new_ads:
                    logger.info("📢 tg=%d → %d нових авто", tg_id, len(new_ads))
                    sent = await notify_service.send_batch(self.bot, tg_id, new_ads)
                    logger.info("✓ Надіслано: %d/%d", sent, len(new_ads))
                else:
                    logger.debug("— tg=%d: нічого нового", tg_id)

            # Невелика пауза між URL щоб не перевантажувати OLX
            await asyncio.sleep(3)

    # ─────────────────────────────────────────
    # PARSER STATE
    # ─────────────────────────────────────────

    async def _update_parser_state(self, status: str) -> None:
        try:
            async with get_db() as conn:
                await conn.execute(
                    "UPDATE parser_state SET last_run=datetime('now'), status=? WHERE id=1",
                    (status,)
                )
                await conn.commit()
        except Exception:
            pass
