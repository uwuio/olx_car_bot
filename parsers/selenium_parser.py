"""
parsers/selenium_parser.py — Selenium-based OLX парсер (УЛУЧШЕННЫЙ).

Улучшения:
  ✓ Агрессивный скрол + wait для lazy-loading фото
  ✓ Правильное срабатывание всех img элементов
  ✓ Повторный скрол в конце для final фото
  ✓ Более надежный способ ожидания загрузки изображений
"""

import asyncio
import logging
import re
import time
from typing import Optional

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager

from parsers.base import BaseParser, CarAd
from config import CHROME_USER_AGENT, PAGE_WAIT_TIMEOUT

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────
# CSS / XPATH selectors
# ─────────────────────────────────────────────────────────────
SEL_CARD        = "[data-cy='l-card']"
SEL_TITLE       = "h6"
SEL_TITLE_ALT   = "[data-testid='ad-title']"
SEL_PRICE       = "[data-testid='ad-price']"
SEL_LOCATION    = "[data-testid='location-date']"
SEL_IMG         = "img"
SEL_PARAMS      = "[data-testid='ad-params-summary']"


class SeleniumParser(BaseParser):
    """Парсер на базі Selenium + Chrome (stealth, без headless)."""

    def __init__(self) -> None:
        self._driver: Optional[webdriver.Chrome] = None

    # ─────────────────────────────────────────────────────────
    # LIFECYCLE
    # ─────────────────────────────────────────────────────────

    async def setup(self) -> None:
        """Запускає Chrome в stealth-режимі."""
        self._driver = await asyncio.to_thread(self._init_chrome)
        logger.info("✓ SeleniumParser: Chrome готовий")

    async def teardown(self) -> None:
        if self._driver:
            try:
                self._driver.quit()
                logger.info("✓ Chrome закрито")
            except Exception:
                pass
            self._driver = None

    async def restart(self) -> None:
        logger.warning("🔁 Перезапускаю Chrome...")
        await self.teardown()
        await asyncio.sleep(3)
        await self.setup()

    def is_alive(self) -> bool:
        if not self._driver:
            return False
        try:
            _ = self._driver.current_url
            return True
        except Exception:
            return False

    # ─────────────────────────────────────────────────────────
    # CHROME INIT (stealth)
    # ─────────────────────────────────────────────────────────

    def _init_chrome(self) -> webdriver.Chrome:
        options = Options()

        # НЕ headless — OLX детектує
        options.add_argument("--start-minimized")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--window-size=1920,1080")
        options.add_argument("--disable-extensions")
        options.add_argument(f"user-agent={CHROME_USER_AGENT}")

        # ✅ Картинки ВКЛЮЧЕНІ
        options.add_experimental_option(
            "prefs",
            {"profile.managed_default_content_settings.images": 1}
        )

        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)

        # CDP: перекриваємо navigator.webdriver
        driver.execute_cdp_cmd(
            "Page.addScriptToEvaluateOnNewDocument",
            {"source": "Object.defineProperty(navigator,'webdriver',{get:()=>undefined});"}
        )

        return driver

    # ─────────────────────────────────────────────────────────
    # FETCH
    # ─────────────────────────────────────────────────────────

    async def fetch_ads(self, url: str) -> list[CarAd]:
        """Завантажує сторінку та повертає список CarAd (тільки сьогоднішні)."""
        if not self.is_alive():
            await self.restart()

        ads = await asyncio.to_thread(self._parse_sync, url)
        return ads

    # ─────────────────────────────────────────────────────────
    # 🔥 УЛУЧШЕННЫЙ СКРОЛ ДЛЯ LAZY-LOADING ФОТО
    # ─────────────────────────────────────────────────────────

    def _scroll_and_load_images(self, driver, max_scrolls: int = 10) -> None:
        """
        Агрессивный скрол для полной загрузки всех lazy-loaded фото.
        
        Стратегия:
        1. Скрол вниз с паузами между скролами
        2. Триггер scroll события для запуска lazy loading
        3. Повторный скрол если высота страницы изменилась
        4. Ожидание загрузки img элементов
        5. Скрол вверх в конце
        """
        logger.info("🖼️  ЭТАП 1: Агрессивный скрол для загрузки фото...")
        
        try:
            # ЭТАП 1: Основной скрол вниз
            last_height = driver.execute_script("return document.body.scrollHeight")
            scroll_count = 0
            
            while scroll_count < max_scrolls:
                # Скрол на 1500px за раз (больше чем было)
                driver.execute_script("window.scrollBy(0, 1500);")
                
                # Триггер scroll событий для lazy loading
                driver.execute_script("""
                    var evt = new Event('scroll', { bubbles: true });
                    window.dispatchEvent(evt);
                """)
                
                # ⏳ Пауза для загрузки фото
                time.sleep(0.8)
                
                # Проверка новой высоты
                new_height = driver.execute_script("return document.body.scrollHeight")
                if new_height == last_height:
                    logger.debug("  ✓ Достигнут конец страницы на скроле #%d", scroll_count)
                    break
                
                last_height = new_height
                scroll_count += 1
                logger.debug("  Прокрутка #%d (высота: %d px)", scroll_count, new_height)
            
            # ЭТАП 2: Ждем полной загрузки всех img элементов
            logger.info("🖼️  ЭТАП 2: Ожидание загрузки всех img элементов...")
            try:
                wait = WebDriverWait(driver, 15)  # Увеличил timeout до 15 сек
                
                # Ждем пока большинство img будут с src/data-src
                wait.until(lambda d: len([
                    img for img in d.find_elements(By.TAG_NAME, "img")
                    if img.get_attribute("src") or 
                       img.get_attribute("data-src") or
                       img.get_attribute("srcset") or
                       img.get_attribute("data-srcset")
                ]) > 5)  # Минимум 5 изображений должны быть загружены
                
                loaded_imgs = len([
                    img for img in d.find_elements(By.TAG_NAME, "img")
                    if img.get_attribute("src") or img.get_attribute("data-src")
                ])
                logger.info("  ✓ Загружено изображений: %d", loaded_imgs)
                
            except Exception as e:
                logger.warning("  ⚠️  Timeout ожидания (может быть OK): %s", str(e)[:60])
            
            # ЭТАП 3: Финальный скрол для страховки
            logger.info("🖼️  ЭТАП 3: Финальный скрол для загрузки оставшихся фото...")
            for i in range(3):
                driver.execute_script("window.scrollBy(0, 800);")
                time.sleep(0.5)
                driver.execute_script("""
                    var evt = new Event('scroll', { bubbles: true });
                    window.dispatchEvent(evt);
                """)
            
            logger.info("✓ Скрол завершен, все фото должны быть загружены")
            
        except Exception as e:
            logger.warning("⚠️  Ошибка при скроле: %s", str(e)[:80])
        
        finally:
            # Возвращаемся вверх
            driver.execute_script("window.scrollTo(0, 0);")

    def _parse_sync(self, url: str) -> list[CarAd]:
        driver = self._driver
        ads: list[CarAd] = []

        try:
            current_base = driver.current_url.split("?")[0]
            target_base = url.split("?")[0]

            if current_base == target_base:
                logger.info("🔄 Hard refresh...")
                driver.execute_script("location.reload(true);")
            else:
                logger.info("🌐 Відкриваю: %s", url[:80])
                driver.get(url)

            wait = WebDriverWait(driver, PAGE_WAIT_TIMEOUT)

            try:
                wait.until(EC.presence_of_all_elements_located(
                    (By.CSS_SELECTOR, SEL_CARD)
                ))
            except Exception:
                logger.warning("⚠️ Картки не знайдено або timeout")
                return []

            # 🔥 ВЫЗЫВАЕМ УЛУЧШЕННЫЙ СКРОЛ ДЛЯ ЗАГРУЗКИ ФОТО
            self._scroll_and_load_images(driver, max_scrolls=10)

            # Получаем все карточки
            cards = driver.find_elements(By.CSS_SELECTOR, SEL_CARD)
            logger.info("📦 Знайдено карток: %d", len(cards))

            for idx, card in enumerate(cards, 1):
                try:
                    ad = self._extract_card_data(card, idx)
                    if ad and ad.is_today:
                        ads.append(ad)
                except Exception as e:
                    logger.debug("⚠️ Картка #%d: %s", idx, str(e)[:80])

            with_photo = sum(1 for ad in ads if ad.photo)
            logger.info("✅ Сьогоднішніх: %d (з фото: %d)", len(ads), with_photo)

        except Exception as e:
            logger.error("❌ Помилка парсингу: %s", str(e)[:120])

        return ads

    def _extract_card_data(self, card, idx: int) -> Optional[CarAd]:
        """Витягти інформацію з картки."""
        try:
            # URL і ID
            link = card.find_element(By.TAG_NAME, "a")
            raw_url = link.get_attribute("href") or ""
            
            if not raw_url or "promoted" in raw_url:
                return None

            ad_id = self._extract_id(raw_url)
            url_full = raw_url.split("?")[0]

            # НАЗВА
            title = "Авто"
            try:
                h4 = card.find_element(By.CSS_SELECTOR, "h4")
                title = h4.text.strip()
                if title and len(title) >= 2:
                    logger.debug("📌 Картка #%d: назва з H4", idx)
            except Exception:
                try:
                    full_text = link.text.strip()
                    if full_text:
                        lines = full_text.split("\n")
                        title = lines[0].strip()
                        if not title and len(lines) > 1:
                            title = lines[1].strip()
                    
                    if not title or len(title) < 3:
                        title = link.get_attribute("title") or "Авто"
                except Exception:
                    pass

            # ЦІНА
            try:
                price = card.find_element(By.CSS_SELECTOR, SEL_PRICE).text.strip()
            except Exception:
                price = "Ціна не вказана"

            # ЛОКАЦІЯ + ЧАС
            location = ""
            time_str = ""
            is_today = False

            try:
                loc_el = card.find_element(By.CSS_SELECTOR, SEL_LOCATION)
                loc_text = loc_el.text.strip()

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

            except Exception:
                pass

            if not is_today:
                return CarAd(
                    ad_id=ad_id, title=title, price=price,
                    params="", url=url_full, location=location,
                    time_str=time_str, is_today=False
                )

            # ПАРАМЕТРИ
            params = ""
            try:
                params = card.find_element(By.CSS_SELECTOR, SEL_PARAMS).text.strip()
            except Exception:
                try:
                    spans = card.find_elements(By.CSS_SELECTOR, "p, span")
                    candidates = [
                        s.text.strip() for s in spans
                        if any(x in s.text for x in ["км", "л", "куб", "тис"])
                    ]
                    params = " • ".join(candidates[:3])
                except Exception:
                    pass

            # 🖼️ ФОТО (УЛУЧШЕННАЯ ЛОГИКА)
            photo = None
            try:
                # Способ 1: img элемент
                try:
                    img = card.find_element(By.TAG_NAME, "img")
                    
                    # Проверяем все возможные атрибуты в порядке приоритета
                    photo = (
                        img.get_attribute("src") or
                        img.get_attribute("data-src") or
                        img.get_attribute("data-lazy-src") or
                        img.get_attribute("data-original") or
                        img.get_attribute("data-normal")
                    )
                    
                    if not photo:
                        data_srcset = img.get_attribute("data-srcset")
                        if data_srcset and len(data_srcset) > 5:
                            photo = data_srcset.split(",")[0].strip().split()[0]
                        
                        if not photo:
                            srcset = img.get_attribute("srcset")
                            if srcset and len(srcset) > 5:
                                photo = srcset.split(",")[0].strip().split()[0]
                    
                    if photo and len(photo) > 10:
                        logger.debug("📸 Картка #%d (img): +", idx)
                except Exception:
                    pass
                
                # Способ 2: picture элемент
                if not photo:
                    try:
                        picture = card.find_element(By.TAG_NAME, "picture")
                        sources = picture.find_elements(By.TAG_NAME, "source")
                        for source in sources:
                            srcset = source.get_attribute("srcset")
                            if srcset and len(srcset) > 5:
                                photo = srcset.split(",")[0].strip().split()[0]
                                if photo and len(photo) > 10:
                                    logger.debug("📸 Картка #%d (picture): +", idx)
                                    break
                    except Exception:
                        pass
                
                # Способ 3: background-image
                if not photo:
                    try:
                        divs = card.find_elements(By.CSS_SELECTOR, "div[style*='background']")
                        for div in divs[:3]:
                            style = div.get_attribute("style")
                            if style and "url(" in style:
                                match = re.search(r"url\(['\"]?([^'\"()]+)['\"]?\)", style)
                                if match:
                                    photo = match.group(1)
                                    if photo and len(photo) > 10:
                                        logger.debug("📸 Картка #%d (background): +", idx)
                                        break
                    except Exception:
                        pass
                
                # Нормализация URL
                if photo:
                    photo = photo.strip()
                    
                    if photo.startswith("//"):
                        photo = "https:" + photo
                    elif photo.startswith("/"):
                        photo = "https://www.olx.ua" + photo
                    elif not photo.startswith("http"):
                        photo = None
                    
                    # Валидация
                    if photo:
                        if any(skip in photo.lower() for skip in ["data:", "svg", "placeholder", "1x1", "gif", "no_thumbnail"]):
                            photo = None
                        elif len(photo) < 15:
                            photo = None
                
                if not photo:
                    logger.debug("❌ Картка #%d: фото не знайдено", idx)
                        
            except Exception as e:
                logger.debug("⚠️ Помилка фото: %s", str(e)[:80])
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
        try:
            if "ID" in url:
                return url.split("ID")[1].split(".")[0]
        except Exception:
            pass
        return url
