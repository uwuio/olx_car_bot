#!/usr/bin/env python3
"""
Test improved photo loading with scrolling and lazy-load triggers.
"""

import asyncio
from parsers.selenium_parser import SeleniumParser
from utils.olx_url_builder import build_olx_url

async def main():
    print("=" * 70)
    print("IMPROVED PHOTO LOADING TEST - With Scrolling")
    print("=" * 70)
    print()
    
    parser = SeleniumParser()
    await parser.setup()
    
    try:
        url = build_olx_url(city_slug="lv")
        print(f"Parsing: {url}\n")
        
        ads = await parser.fetch_ads(url)
        print(f"Extracted {len(ads)} listings\n")
        
        # Statistics
        with_photos = 0
        with_valid_urls = 0
        
        print("Photo Loading Results:")
        print("-" * 70)
        
        for i, ad in enumerate(ads[:20], 1):
            title = ad.title[:40] if ad.title else "Unknown"
            
            if ad.photo:
                with_photos += 1
                # Check if it's a real URL
                if "olxcdn" in ad.photo or "apollo" in ad.photo:
                    with_valid_urls += 1
                    status = "[OK] Real photo"
                    photo_preview = ad.photo[:50] + "..."
                else:
                    status = "[?] Unexpected URL"
                    photo_preview = ad.photo[:50] + "..."
            else:
                status = "[NO] No photo"
                photo_preview = "(none)"
            
            print(f"{i:2d}. {title:40s} {status:20s} {photo_preview}")
        
        print("\n" + "=" * 70)
        print("STATISTICS:")
        print(f"  Total ads: {len(ads)}")
        print(f"  Ads with photos (first 20): {with_photos}/20")
        print(f"  Valid photo URLs: {with_valid_urls}/20")
        
        if len(ads) >= 20:
            photo_rate = (with_photos / 20) * 100
            print(f"  Photo success rate: {photo_rate:.1f}%")
        
        print("=" * 70)
        
    finally:
        await parser.teardown()

if __name__ == "__main__":
    asyncio.run(main())
