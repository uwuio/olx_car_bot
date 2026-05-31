#!/usr/bin/env python3
"""
Debug script to test Selenium parser and see extracted data.
"""

import asyncio
import logging
from parsers.selenium_parser import SeleniumParser
from utils.olx_url_builder import build_olx_url

# Setup detailed logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-8s | %(name)-20s | %(message)s'
)
logger = logging.getLogger(__name__)

# Suppress verbose library logs
logging.getLogger("selenium").setLevel(logging.WARNING)
logging.getLogger("urllib3").setLevel(logging.WARNING)

async def main():
    parser = SeleniumParser()
    await parser.setup()
    
    try:
        # Build test URL (Lviv, cars, basic filters)
        url = build_olx_url(city_slug="lv")
        
        logger.info(f"🔍 Тестування URL: {url[:100]}...")
        
        # Parse
        ads = await parser.fetch_ads(url)
        
        logger.info(f"\n{'='*80}")
        logger.info(f"✅ Витягнуто {len(ads)} оголошень")
        logger.info(f"{'='*80}\n")
        
        # Print details for each ad
        for i, ad in enumerate(ads[:5], 1):  # Show first 5
            logger.info(f"📌 АД #{i}:")
            logger.info(f"   ID: {ad.ad_id}")
            logger.info(f"   Назва: {ad.title}")
            logger.info(f"   Ціна: {ad.price}")
            logger.info(f"   Параметри: {ad.params}")
            logger.info(f"   Локація: {ad.location}")
            logger.info(f"   Час: {ad.time_str}")
            logger.info(f"   Фото URL: {ad.photo[:60] if ad.photo else 'НЕМАЄ'}...")
            logger.info("")
        
        # Summary
        with_photo = sum(1 for ad in ads if ad.photo)
        logger.info(f"{'='*80}")
        logger.info(f"Статистика:")
        logger.info(f"  Всього: {len(ads)}")
        logger.info(f"  З фото: {with_photo}/{len(ads)} ({100*with_photo//len(ads) if ads else 0}%)")
        logger.info(f"  Без фото: {len(ads) - with_photo}")
        
    finally:
        await parser.teardown()

if __name__ == "__main__":
    asyncio.run(main())
