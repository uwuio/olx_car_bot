#!/usr/bin/env python3
"""
Full parser test - verify titles and photos extraction.
"""

import asyncio
from parsers.selenium_parser import SeleniumParser
from utils.olx_url_builder import build_olx_url

async def test():
    parser = SeleniumParser()
    await parser.setup()
    
    try:
        url = build_olx_url(city_slug="lv")
        ads = await parser.fetch_ads(url)
        
        print(f'Total ads extracted: {len(ads)}\n')
        
        titles_good = 0
        photos_good = 0
        
        for i, ad in enumerate(ads[:15]):
            title_display = ad.title[:50] + "..." if len(ad.title) > 50 else ad.title
            print(f'Ad #{i+1}:')
            print(f'  Title: {title_display}')
            print(f'  Price: {ad.price}')
            photo_count = len(ad.photo) if ad.photo else 0
            print(f'  Photos: {photo_count}')
            
            if ad.title and ad.title != 'Авто' and len(ad.title) > 5:
                titles_good += 1
            if ad.photo:
                photos_good += 1
        
        print('\n' + '='*60)
        print(f'Good titles (not Авто): {titles_good}/15')
        print(f'Listings with photos: {photos_good}/15')
    finally:
        await parser.teardown()

asyncio.run(test())
