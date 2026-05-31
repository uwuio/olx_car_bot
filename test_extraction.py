#!/usr/bin/env python3
"""
Minimal test to see what's actually in link.text and img elements.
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

# Selectors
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
        print(f"Opening: {url[:80]}...")
        driver.get(url)
        
        wait = WebDriverWait(driver, PAGE_WAIT_TIMEOUT)
        wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, SEL_CARD)))
        
        cards = driver.find_elements(By.CSS_SELECTOR, SEL_CARD)
        print(f"\nFound {len(cards)} cards. Analyzing first 3...\n")
        
        for idx, card in enumerate(cards[:3], 1):
            print(f"{'='*80}")
            print(f"Card #{idx}:")
            print(f"{'='*80}")
            
            # Try to get link and text
            try:
                link = card.find_element(By.TAG_NAME, "a")
                full_text = link.text.strip()
                print(f"\nlink.text (raw):\n{repr(full_text)}\n")
                
                lines = full_text.split("\n")
                print(f"Lines ({len(lines)} total):")
                for i, line in enumerate(lines):
                    print(f"  [{i}]: {repr(line)}")
                
                # Try other title methods
                title_attr = link.get_attribute("title")
                print(f"\nlink.get_attribute('title'): {repr(title_attr)}")
                
                aria_label = link.get_attribute("aria-label")
                print(f"link.get_attribute('aria-label'): {repr(aria_label)}")
                
            except Exception as e:
                print(f"Error getting link text: {e}")
            
            # Try to get images
            print(f"\n{'-'*80}")
            print("Image extraction:")
            try:
                imgs = card.find_elements(By.TAG_NAME, "img")
                print(f"Found {len(imgs)} img elements")
                
                for i, img in enumerate(imgs[:3]):
                    src = img.get_attribute("src")
                    data_src = img.get_attribute("data-src")
                    data_lazy = img.get_attribute("data-lazy-src")
                    srcset = img.get_attribute("srcset")
                    
                    print(f"\nImg #{i}:")
                    print(f"  src: {repr(src[:50] if src else None)}...")
                    print(f"  data-src: {repr(data_src[:50] if data_src else None)}...")
                    print(f"  data-lazy-src: {repr(data_lazy[:50] if data_lazy else None)}...")
                    print(f"  srcset: {repr(srcset[:50] if srcset else None)}...")
                    
            except Exception as e:
                print(f"Error getting images: {e}")
            
            print()
        
    finally:
        driver.quit()

if __name__ == "__main__":
    asyncio.run(test())
