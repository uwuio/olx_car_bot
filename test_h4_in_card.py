#!/usr/bin/env python3
"""
Find exactly where H4 is in the card DOM.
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
        card = cards[0]
        
        # Search for H4 in CARD, not in LINK
        print("Searching for H4 elements...\n")
        
        h4s_in_card = card.find_elements(By.TAG_NAME, "h4")
        print(f"H4 elements in card: {len(h4s_in_card)}")
        
        for i, h4 in enumerate(h4s_in_card[:3]):
            text = h4.text.strip()
            print(f"  [{i}] H4 text: {repr(text)}")
        
        print("\n" + "="*80)
        print("Full card.text:")
        print("="*80)
        full_text = card.text
        lines = full_text.split('\n')
        print(f"Total lines: {len(lines)}")
        for i, line in enumerate(lines[:10]):
            print(f"  [{i}]: {repr(line)}")
        
    finally:
        driver.quit()

if __name__ == "__main__":
    asyncio.run(test())
