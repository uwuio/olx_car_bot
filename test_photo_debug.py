#!/usr/bin/env python3
"""
Debug photo extraction per card - find which cards have photos and why.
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
        
        total_with_photo = 0
        
        for idx, card in enumerate(cards[:15], 1):
            print(f"Card #{idx}:")
            
            # Get title
            try:
                h4 = card.find_element(By.TAG_NAME, "h4")
                title = h4.text.strip()[:40]
            except:
                title = "Unknown"
            print(f"  Title: {title}")
            
            # Check for images
            imgs = card.find_elements(By.TAG_NAME, "img")
            print(f"  Total IMG tags: {len(imgs)}")
            
            # Check each image
            for i, img in enumerate(imgs):
                src = img.get_attribute("src") or ""
                alt = img.get_attribute("alt") or ""
                
                # Is it a real photo or placeholder?
                is_placeholder = "no_thumbnail" in src or "placeholder" in src
                is_real = "olxcdn" in src or "apollo" in src
                
                print(f"    Img #{i}: src={src[:50]}... [placeholder={is_placeholder}, real={is_real}]")
                
                if is_real and not is_placeholder:
                    total_with_photo += 1
                    print(f"      -> VALID PHOTO")
            
            print()
        
        print(f"Total cards with REAL photos: {total_with_photo}/15")
        
    finally:
        driver.quit()

if __name__ == "__main__":
    asyncio.run(test())
