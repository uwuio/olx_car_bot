#!/usr/bin/env python3
"""
Test H4 extraction with detailed logging.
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
        
        for idx, card in enumerate(cards[:5], 1):
            print(f"Card #{idx}:")
            
            link = card.find_element(By.TAG_NAME, "a")
            print(f"  link found: OK")
            
            # Try H4 in CARD (not in link)
            try:
                h4 = card.find_element(By.TAG_NAME, "h4")
                h4_text = h4.text.strip()
                print(f"  H4 found: YES, text={repr(h4_text)}")
            except Exception as e:
                h4_text = None
                print(f"  H4 found: NO ({type(e).__name__})")
            
            # Try link.text
            link_text = link.text.strip()
            print(f"  link.text: {repr(link_text[:50] if link_text else '')}")
            
            # Final title
            if h4_text and len(h4_text) >= 2:
                title = h4_text
                method = "H4"
            elif link_text:
                title = link_text.split('\n')[0].strip()
                method = "link.text"
            else:
                title = "Авто"
                method = "DEFAULT"
            
            print(f"  FINAL: {repr(title)} (from {method})")
            print()
        
    finally:
        driver.quit()

if __name__ == "__main__":
    asyncio.run(test())
