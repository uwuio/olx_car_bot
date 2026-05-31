#!/usr/bin/env python3
"""
Integration test - verify parser works in bot context.
Shows extracted titles and photos like they would appear in Telegram.
"""

import asyncio
from parsers.selenium_parser import SeleniumParser
from utils.olx_url_builder import build_olx_url

async def main():
    print("=" * 70)
    print("BOT INTEGRATION TEST - Parser Output")
    print("=" * 70)
    print()
    
    parser = SeleniumParser()
    await parser.setup()
    
    try:
        url = build_olx_url(city_slug="lv")
        print(f"Parsing: {url}\n")
        
        ads = await parser.fetch_ads(url)
        print(f"Extracted {len(ads)} listings\n")
        
        # Show like they would appear in bot
        stats = {
            "with_photos": 0,
            "with_price": 0,
            "with_title": 0,
        }
        
        print("Sample Output (first 10 listings):")
        print("-" * 70)
        
        for i, ad in enumerate(ads[:10], 1):
            # Check quality
            if ad.photo:
                stats["with_photos"] += 1
            if ad.price and ad.price != "Ціна не вказана":
                stats["with_price"] += 1
            if ad.title and ad.title != "Авто":
                stats["with_title"] += 1
            
            # Output like bot would show
            print(f"\n#{i} {ad.title}")
            print(f"   {ad.price} | {ad.location}")
            print(f"   {ad.params}")
            if ad.photo:
                print(f"   [Photo] {ad.photo[:50]}...")
            else:
                print(f"   [No photo]")
            print(f"   {ad.url}")
        
        print("\n" + "=" * 70)
        print("STATISTICS:")
        print(f"  Good titles: {stats['with_title']}/{min(10, len(ads))}")
        print(f"  With photos: {stats['with_photos']}/{min(10, len(ads))}")
        print(f"  With price: {stats['with_price']}/{min(10, len(ads))}")
        print("=" * 70)
        
    finally:
        await parser.teardown()

if __name__ == "__main__":
    asyncio.run(main())
