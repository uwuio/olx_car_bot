"""
parsers/selenium_parser.py — Selenium-based OLX парсер.

Зберігає всю stealth-логіку оригінального скрипта.
Рефакторинг без ломки робочих частин:
  ✓ Chrome stealth (не headless)
  ✓ navigator.webdriver override через CDP
  ✓ "Сьогодні" фільтр
  ✓ created_at:desc
  ✓ photo src/data-src/srcset fallback
  ✓ restart on session crash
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
# CSS / XPATH selectors — централізовано, легко змінити
# ─────────────────────────────────────────────────────────────
SEL_CARD        = "[data-cy='l-card']"
SEL_TITLE       = "h6"  # Основний селектор
SEL_TITLE_ALT   = "[data-testid='ad-title']"  # Альтернатива якщо OLX змінив структуру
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
    # CHROME INIT (stealth — оригінальна логіка збережена)
    # ─────────────────────────────────────────────────────────

    def _init_chrome(self) -> webdriver.Chrome:
        options = Options()

        # НЕ headless — OLX детектує і рве з'єднання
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

        # Картинки ВКЛЮЧЕНІ щоб витягти src з DOM (Telegram потім їх завантажує)
        # 1 = allow (за замовчуванням), 2 = disable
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

        # Selenium — синхронний; запускаємо в thread
        ads = await asyncio.to_thread(self._parse_sync, url)
        return ads

    # ─────────────────────────────────────────────────────────
    # SYNC PARSE (оригінальна логіка рефакторена)
    # ─────────────────────────────────────────────────────────

    def _scroll_and_load_images(self, driver, max_scrolls: int = 5) -> None:
        """Прокручує сторінку та чекає загрузки ленивих зображень."""
        logger.debug("📜 Прокручування для загрузки ленивих зображень...")
        
        last_height = driver.execute_script("return document.body.scrollHeight")
        scroll_count = 0
        
        while scroll_count < max_scrolls:
            # Прокручуємо на 1000px
            driver.execute_script("window.scrollBy(0, 1000);")
            
            # Спускаємо event для тригерування lazy loading
            driver.execute_script("""
                var evt = new Event('scroll', { bubbles: true });
                window.dispatchEvent(evt);
            """)
            
            # Чекаємо трохи щоб зображення встигли завантажитись
            time.sleep(1)
            
            # Перевіряємо нову висоту
            new_height = driver.execute_script("return document.body.scrollHeight")
            if new_height == last_height:
                logger.debug("  Досягнуто кінець сторінки")
                break
            
            last_height = new_height
            scroll_count += 1
            logger.debug("  Прокрутка #%d...", scroll_count)
        
        # Дождемся загрузки всех изображений
        logger.debug("  Чекаємо завантаження всіх зображень...")
        try:
            wait = WebDriverWait(driver, 10)
            # Чекаємо щоб всі img мали src або data-src
            wait.until(lambda d: len([
                img for img in d.find_elements(By.TAG_NAME, "img")
                if img.get_attribute("src") or img.get_attribute("data-src")
            ]) > 0)
        except Exception:
            logger.debug("  Timeout при очікуванні зображень (не критично)")
        
        # Прокручуємо назад вгору для правильного стану
        driver.execute_script("window.scrollTo(0, 0);")
        logger.debug("✓ Прокручування завершено, повернені вгору")

    def _parse_sync(self, url: str) -> list[CarAd]:
        driver = self._driver
        ads: list[CarAd] = []

        try:
            current_base = driver.current_url.split("?")[0]
            target_base  = url.split("?")[0]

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

            # Прокручуємо сторінку для загрузки ленивих зображень
            self._scroll_and_load_images(driver)

            # Чекаємо трохи щоб картинки встигли завантажитись
            try:
                wait.until(EC.presence_of_all_elements_located(
                    (By.CSS_SELECTOR, f"{SEL_CARD} img")
                ))
            except Exception:
                logger.warning("⚠️ Картинки не завантажилися")
                # Не критично - продовжуємо без картинок

            cards = driver.find_elements(By.CSS_SELECTOR, SEL_CARD)
            logger.info("📦 Знайдено карток: %d", len(cards))

            for idx, card in enumerate(cards, 1):
                try:
                    ad = self._extract_card(card, idx)
                    if ad and ad.is_today:
                        ads.append(ad)
                except Exception as e:
                    logger.debug("⚠️ Картка #%d: %s", idx, e)

            with_photo = sum(1 for ad in ads if ad.photo)
            logger.info("✅ Сьогоднішніх: %d (з фото: %d)", len(ads), with_photo)

        except Exception as e:
            err = str(e)
            logger.error("❌ Помилка парсингу: %s", err[:120])
            # Сигнал для scheduler — потрібен restart
            if any(x in err for x in ["session", "connection", "refused", "10054", "10061"]):
                raise RuntimeError(f"chrome_session_dead: {err}") from e

        return ads

    def _extract_card(self, card, idx: int) -> Optional[CarAd]:
        # URL + ID
        try:
            link = card.find_element(By.CSS_SELECTOR, "a")
            raw_url = link.get_attribute("href") or ""
        except Exception:
            return None

        if not raw_url or "promoted" in raw_url:
            return None

        ad_id = self._extract_id(raw_url)
        url_full = raw_url.split("?")[0]   # прибираємо UTM

        # Заголовок - спершу в H4, потім з посилання
        title = "Авто"
        try:
            # Спосіб 1: H4 прямо в КАРТОЧЦІ (не в посиланні)
            try:
                h4 = card.find_element(By.TAG_NAME, "h4")
                title = h4.text.strip()
                if title and len(title) >= 2:
                    logger.debug("📌 Картка #%d: назва з H4 в карточці", idx)
            except Exception:
                # Спосіб 2: З посилання якщо H4 не знайдено
                link = card.find_element(By.TAG_NAME, "a")
                full_text = link.text.strip()
                if full_text:
                    lines = full_text.split("\n")
                    title = lines[0].strip()
                    if not title and len(lines) > 1:
                        title = lines[1].strip()
                
                # Спосіб 3: title атрибут
                if not title or len(title) < 3:
                    title = link.get_attribute("title") or "Авто"
                
                if title != "Авто":
                    logger.debug("📌 Картка #%d: назва з альтернативного способу", idx)
                
        except Exception as e:
            logger.debug("⚠️ Картка #%d: помилка назва: %s", idx, str(e)[:40])

        # Ціна
        try:
            price = card.find_element(By.CSS_SELECTOR, SEL_PRICE).text.strip()
        except Exception:
            price = "Ціна не вказана"

        # Локація + час
        location = ""
        time_str = ""
        is_today = False

        try:
            loc_el = card.find_element(By.CSS_SELECTOR, SEL_LOCATION)
            loc_text = loc_el.text.strip()

            # Формат: "Львів\nСьогодні, 14:23"
            parts = [p.strip() for p in loc_text.split("\n") if p.strip()]
            if len(parts) >= 2:
                location = parts[0]
                time_raw = parts[1]
            elif len(parts) == 1:
                # Може бути "Львів, Сьогодні 14:23"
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
                # Витягуємо тільки час "14:23"
                import re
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

        # Параметри авто (рік, пробіг, паливо, КПП)
        params = ""
        try:
            params = card.find_element(
                By.CSS_SELECTOR, SEL_PARAMS
            ).text.strip()
        except Exception:
            # Fallback: шукаємо малий текст у картці
            try:
                spans = card.find_elements(By.CSS_SELECTOR, "p, span")
                candidates = [
                    s.text.strip() for s in spans
                    if any(x in s.text for x in ["км", "л", "куб", "тис"])
                ]
                params = " • ".join(candidates[:3])
            except Exception:
                pass

        # Фото: витягуємо з усіх можливих місць
        photo = None
        try:
            # Спосіб 1: Знаходимо перший img у картці
            try:
                img = card.find_element(By.TAG_NAME, "img")
                
                # Після прокрутки та lazy loading - перевіряємо всі можливі атрибути
                # в порядку спадання ймовірності наявності реального URL
                photo = (
                    img.get_attribute("src") or
                    img.get_attribute("data-src") or
                    img.get_attribute("data-lazy-src") or
                    img.get_attribute("data-original") or
                    img.get_attribute("data-normal")
                )
                
                # Якщо src/data-src не знайдено - пробуємо srcset (приоритет для lazy)
                if not photo:
                    # Спочатку data-srcset (від lazy loading)
                    data_srcset = img.get_attribute("data-srcset")
                    if data_srcset and len(data_srcset) > 5:
                        photo = data_srcset.split(",")[0].strip().split()[0]
                    
                    # Потім звичайний srcset
                    if not photo:
                        srcset = img.get_attribute("srcset")
                        if srcset and len(srcset) > 5:
                            # srcset має формат: "url1 1x, url2 2x" - беремо першу
                            photo = srcset.split(",")[0].strip().split()[0]
                
                if photo and len(photo) > 10:
                    logger.debug("📸 Картка #%d (img): фото знайдено", idx)
            except Exception:
                pass
            
            # Спосіб 2: Шукаємо у picture елементі
            if not photo:
                try:
                    picture = card.find_element(By.TAG_NAME, "picture")
                    sources = picture.find_elements(By.TAG_NAME, "source")
                    for source in sources:
                        srcset = source.get_attribute("srcset")
                        if srcset and len(srcset) > 5:
                            photo = srcset.split(",")[0].strip().split()[0]
                            if photo and len(photo) > 10:
                                logger.debug("📸 Картка #%d (picture): фото знайдено", idx)
                                break
                except Exception:
                    pass
            
            # Спосіб 3: Шукаємо через background-image у CSS
            if not photo:
                try:
                    divs = card.find_elements(By.CSS_SELECTOR, "div[style*='background']")
                    for div in divs[:3]:  # Перевіряємо перші 3
                        style = div.get_attribute("style")
                        if style and "url(" in style:
                            match = re.search(r"url\(['\"]?([^'\"()]+)['\"]?\)", style)
                            if match:
                                photo = match.group(1)
                                if photo and len(photo) > 10:
                                    logger.debug("📸 Картка #%d (background): фото знайдено", idx)
                                    break
                except Exception:
                    pass
            
            # Нормалізуємо URL фото
            if photo:
                photo = photo.strip()
                
                # Протокол
                if photo.startswith("//"):
                    photo = "https:" + photo
                elif photo.startswith("/"):
                    photo = "https://www.olx.ua" + photo
                elif not photo.startswith("http"):
                    photo = None
                
                # Валідація
                if photo:
                    # Пропускаємо невалідні
                    if any(skip in photo.lower() for skip in ["data:", "svg", "placeholder", "1x1", "gif", "no_thumbnail"]):
                        photo = None
                    elif len(photo) < 15:  # Мінімальна довжина URL
                        photo = None
                    else:
                        logger.debug("📸 Картка #%d: %s", idx, photo[:60])
            
            if not photo:
                logger.debug("❌ Картка #%d: фото не знайдено", idx)
                    
        except Exception as e:
            logger.debug("⚠️ Помилка при витяганні фото: %s", str(e)[:80])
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

    @staticmethod
    def _extract_id(url: str) -> str:
        try:
            if "ID" in url:
                return url.split("ID")[1].split(".")[0]
        except Exception:
            pass
        return url
