"""
parsers/http_parser.py — HTTP-based OLX parser (без Selenium)

Швидше, надійніше, без браузера та лімітів:
  ✓ requests + BeautifulSoup
  ✓ Витяганяя назви і фото напрямки з HTML
  ✓ Без Google API лімітів
  ✓ ~2-3 сек на 50+ карточок
"""

import asyncio
import logging
import re
from datetime import datetime
from typing import List, Optional
from urllib.parse import urljoin

import aiohttp
from bs4 import BeautifulSoup

from parsers.base import BaseParser, CarAd
from config import CHROME_USER_AGENT, PAGE_WAIT_TIMEOUT

logger = logging.getLogger(__name__)


class HttpParser(BaseParser):
    """Парсер на базі HTTP requests + BeautifulSoup (без Selenium)."""

    def __init__(self) -> None:
        self._session: Optional[aiohttp.ClientSession] = None

    async def setup(self) -> None:
        """準備HTTP сессію."""
        self._session = aiohttp.ClientSession()
        logger.info("✓ HttpParser: готовий")

    async def teardown(self) -> None:
        if self._session:
            await self._session.close()
            logger.info("✓ HTTP сессія закрита")
        self._session = None

    async def restart(self) -> None:
        """Перезапустити сессію."""
        await self.teardown()
        await asyncio.sleep(1)
        await self.setup()

    def is_alive(self) -> bool:
        """Перевірити чи живий парсер."""
        return self._session is not None and not self._session.closed

    async def fetch_ads(self, url: str) -> list[CarAd]:
        """Парсити OLX сторінку."""
        if not self._session:
            await self.setup()

        ads = []
        try:
            logger.info("🌐 Завантажую: %s", url[:80])

            # Правильні заголовки щоб не заблокувати
            headers = {
                "User-Agent": CHROME_USER_AGENT,
                "Referer": "https://www.olx.ua/",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "uk-UA,uk;q=0.9",
                "Accept-Encoding": "gzip, deflate, br",
                "DNT": "1",
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1",
            }

            # Завантажуємо сторінку
            async with self._session.get(
                url,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=30),
                ssl=True
            ) as resp:
                if resp.status != 200:
                    logger.error("❌ Помилка: статус %d", resp.status)
                    return []

                html = await resp.text()

            # Парсимо HTML
            soup = BeautifulSoup(html, "html.parser")
            cards = soup.find_all("div", {"data-cy": "l-card"})
            logger.info("📦 Знайдено карток: %d", len(cards))

            for idx, card in enumerate(cards, 1):
                try:
                    ad = self._extract_card(card, idx)
                    if ad and ad.is_today:
                        ads.append(ad)
                except Exception as e:
                    logger.debug("⚠️ Картка #%d: %s", idx, str(e)[:80])

            with_photo = sum(1 for ad in ads if ad.photo)
            logger.info("✅ Сьогоднішніх: %d (з фото: %d)", len(ads), with_photo)

        except asyncio.TimeoutError:
            logger.error("❌ Timeout при завантаженні")
        except Exception as e:
            err = str(e)
            logger.error("❌ Помилка парсингу: %s", err[:120])

        return ads

    def _extract_card(self, card, idx: int) -> Optional[CarAd]:
        """Витягти інформацію з картки."""
        try:
            # URL
            link = card.find("a")
            if not link or not link.get("href"):
                return None

            raw_url = link.get("href", "")
            if not raw_url or "promoted" in raw_url:
                return None

            ad_id = self._extract_id(raw_url)
            url_full = raw_url.split("?")[0]

            # ═══════════════════════════════════════════════════════════
            # НАЗВА - беремо з title атрибуту або з h6 тегу
            # ═══════════════════════════════════════════════════════════
            title = "Авто"
            
            # Спосіб 1: title атрибут
            title = link.get("title", "").strip()
            if title and len(title) > 3:
                logger.debug("📝 Картка #%d (title): %s", idx, title[:60])
            
            # Спосіб 2: h6 тег у посиланні
            if not title or len(title) <= 3:
                h6 = link.find("h6")
                if h6:
                    title = h6.get_text(strip=True)
                    if title and len(title) > 3:
                        logger.debug("📝 Картка #%d (h6): %s", idx, title[:60])
            
            # Спосіб 3: весь текст з посилання
            if not title or len(title) <= 3:
                text = link.get_text(strip=True)
                if text:
                    lines = text.split("\n")
                    title = lines[0].strip() if lines else ""
                    if title and len(title) > 3:
                        logger.debug("📝 Картка #%d (text): %s", idx, title[:60])
            
            if not title or len(title) <= 3:
                title = "Авто"
            else:
                title = title[:100]

            # ═══════════════════════════════════════════════════════════
            # ЦІНА
            # ═══════════════════════════════════════════════════════════
            price = "Ціна не вказана"
            price_elem = card.find("p", {"data-testid": "ad-price"})
            if price_elem:
                price = price_elem.get_text(strip=True)

            # ═══════════════════════════════════════════════════════════
            # ЛОКАЦІЯ + ЧАС
            # ═══════════════════════════════════════════════════════════
            location = ""
            time_str = ""
            is_today = False

            loc_elem = card.find("p", {"data-testid": "location-date"})
            if loc_elem:
                loc_text = loc_elem.get_text(strip=True)
                parts = [p.strip() for p in loc_text.split("\n") if p.strip()]
                
                if len(parts) >= 2:
                    location = parts[0]
                    time_raw = parts[1]
                elif len(parts) == 1:
                    if "," in parts[0]:
                        sp = parts[0].split(",", 1)
                        location = sp[0].strip()
                        time_raw = sp[1].strip()
                    else:
                        location = parts[0]
                        time_raw = ""
                else:
                    time_raw = ""

                if "Сьогодні" in time_raw or "сьогодні" in time_raw:
                    is_today = True
                    m = re.search(r"\d{1,2}:\d{2}", time_raw)
                    time_str = m.group() if m else time_raw
                else:
                    is_today = False
                    time_str = time_raw

            if not is_today:
                return None

            # ═══════════════════════════════════════════════════════════
            # ПАРАМЕТРИ
            # ═══════════════════════════════════════════════════════════
            params = ""
            params_elem = card.find("p", {"data-testid": "ad-params-summary"})
            if params_elem:
                params = params_elem.get_text(strip=True)

            # ═══════════════════════════════════════════════════════════
            # ФОТО
            # ═══════════════════════════════════════════════════════════
            photo = None
            try:
                # Спосіб 1: img у картці
                img = card.find("img")
                if img:
                    # src, data-src, data-lazy-src
                    photo = (
                        img.get("src") or
                        img.get("data-src") or
                        img.get("data-lazy-src") or
                        img.get("data-original")
                    )

                    # Якщо srcset - беремо першу URL
                    if not photo and img.get("srcset"):
                        srcset = img.get("srcset")
                        photo = srcset.split(",")[0].strip().split()[0]

                # Спосіб 2: picture елемент
                if not photo:
                    picture = card.find("picture")
                    if picture:
                        source = picture.find("source")
                        if source and source.get("srcset"):
                            srcset = source.get("srcset")
                            photo = srcset.split(",")[0].strip().split()[0]

                # Спосіб 3: background-image у CSS
                if not photo:
                    divs = card.find_all("div", style=re.compile(r"background-image"))
                    for div in divs[:3]:
                        style = div.get("style", "")
                        if "url(" in style:
                            match = re.search(r"url\(['\"]?([^'\"()]+)['\"]?\)", style)
                            if match:
                                photo = match.group(1)
                                break

                # Нормалізація URL
                if photo:
                    photo = photo.strip()

                    if photo.startswith("//"):
                        photo = "https:" + photo
                    elif photo.startswith("/"):
                        photo = "https://www.olx.ua" + photo
                    elif not photo.startswith("http"):
                        photo = None

                    # Валідація
                    if photo:
                        if any(skip in photo.lower() for skip in ["data:", "svg", "placeholder", "1x1", "gif"]):
                            photo = None
                        elif len(photo) < 15:
                            photo = None
                        else:
                            logger.debug("📸 Картка #%d: фото %s", idx, photo[:60])
                
                if not photo:
                    logger.debug("❌ Картка #%d: фото не знайдено", idx)

            except Exception as e:
                logger.debug("⚠️ Помилка фото: %s", str(e)[:60])
                photo = None

            return CarAd(
                ad_id=ad_id,
                title=title,
                price=price,
                params=params,
                url=url_full,
                location=location,
                time_str=time_str,
                photo=photo,
                is_today=True,
            )

        except Exception as e:
            logger.debug("⚠️ Ошибка извлечения: %s", str(e)[:80])
            return None

    @staticmethod
    def _extract_id(url: str) -> str:
        """Витягти ID з URL."""
        try:
            # /uk/lifestyle/kniga-300000-12345
            match = re.search(r"-(\w+)/?$", url)
            return match.group(1) if match else "unknown"
        except Exception:
            return "unknown"
