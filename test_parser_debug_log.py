#!/usr/bin/env python3
"""
Debug actual parser photo extraction with detailed logging.
"""

import asyncio
import logging
from parsers.selenium_parser import SeleniumParser
from utils.olx_url_builder import build_olx_url

# Enable detailed logging
logging.basicConfig(
    level=logging.DEBUG,
    format="%(name)s - %(levelname)s - %(message)s"
)

async def test():
    parser = SeleniumParser()
    await parser.setup()
    
    try:
        url = build_olx_url(city_slug="lv")
        ads = await parser.fetch_ads(url)
        
        print(f'\nTotal ads: {len(ads)}\n')
        
        for i, ad in enumerate(ads[:5]):
            print(f'Ad #{i+1}: {ad.title[:40]}')
            print(f'  Photo: {ad.photo[:60] if ad.photo else "None"}...')
            print()
    finally:
        await parser.teardown()

asyncio.run(test())
