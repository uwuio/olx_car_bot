#!/usr/bin/env python3
"""
Test photo extraction - check if photos are being found and extracted.
"""

import asyncio
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
from config import CHROME_USER_AGENT, PAGE_WAIT_TIMEOUT
from utils.olx_url_builder import build_olx_url

SEL_CARD = "div[data-cy='l-card']"

async def test():
    options = Options()
    options.add_argument(f"user-agent={CHROME_USER_AGENT}")
    options.add_experimental_option("prefs", {"profile.managed_default_content_settings.images": 1})
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument",
        {"source": "Object.defineProperty(navigator,'webdriver',{get:()=>undefined});"})
    
    try:
        url = build_olx_url(city_slug="lv")
        driver.get(url)
        
        wait = WebDriverWait(driver, PAGE_WAIT_TIMEOUT)
        wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, SEL_CARD)))
        
        cards = driver.find_elements(By.CSS_SELECTOR, SEL_CARD)
        print(f"Found {len(cards)} cards\n")
        
        photo_count = 0
        for idx, card in enumerate(cards[:10], 1):
            print(f"\nCard #{idx}:")
            
            # Get title for reference
            try:
                h4 = card.find_element(By.TAG_NAME, "h4")
                title = h4.text.strip()[:50]
            except:
                title = "Unknown"
            print(f"  Title: {title}")
            
            # Find all img elements
            imgs = card.find_elements(By.TAG_NAME, "img")
            print(f"  IMG elements: {len(imgs)}")
            
            for img_idx, img in enumerate(imgs):
                src = img.get_attribute("src") or ""
                srcset = img.get_attribute("srcset") or ""
                data_src = img.get_attribute("data-src") or ""
                
                print(f"    Img #{img_idx}:")
                if src:
                    print(f"      src: {src[:60]}...")
                if data_src:
                    print(f"      data-src: {data_src[:60]}...")
                if srcset:
                    print(f"      srcset: {srcset[:60]}...")
                
                # Check if valid photo URL
                if src and ("olxcdn" in src or "apollo" in src):
                    photo_count += 1
                    print(f"      [OK] Valid photo URL")
        
        print(f"\n{'='*80}")
        print(f"Total valid photos found: {photo_count} out of {min(10, len(cards))} cards")
        
    finally:
        driver.quit()

if __name__ == "__main__":
    asyncio.run(test())
