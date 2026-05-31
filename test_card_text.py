#!/usr/bin/env python3
"""
Look for title in entire card structure.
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
        
        # Get the full text content of the entire card
        full_card_text = card.text.strip()
        print("="*80)
        print("FULL CARD TEXT CONTENT")
        print("="*80)
        print(f"\n{repr(full_card_text[:300])}\n")
        
        if full_card_text:
            lines = full_card_text.split('\n')
            print(f"Lines in card ({len(lines)} total):")
            for i, line in enumerate(lines[:15]):
                print(f"  [{i}]: {repr(line)}")
        else:
            print("Card has NO text content!")
        
        # Try to get the page source and search for title hints
        print("\n" + "="*80)
        print("SEARCHING IN PAGE SOURCE")
        print("="*80)
        
        # Get the URL from the link to extract ad_id
        link_href = card.find_element(By.TAG_NAME, "a").get_attribute("href")
        print(f"\nLink href: {link_href}")
        
        # The ad might have hidden data attributes in the card itself
        print("\nCard data attributes:")
        js_code = """
        const card = arguments[0];
        const result = {};
        for (let attr of card.attributes) {
            result[attr.name] = attr.value.substring(0, 100);
        }
        return result;
        """
        attrs = driver.execute_script(js_code, card)
        for key, val in list(attrs.items())[:5]:
            print(f"  {key}: {val}")
        
        # Check for hidden elements with text inside the card
        print("\nSearching for ALL elements with text in card:")
        js_code2 = """
        const card = arguments[0];
        const allElements = card.querySelectorAll('*');
        const textElements = [];
        for (let el of allElements) {
            const text = el.innerText?.trim() || el.textContent?.trim();
            if (text && text.length > 3 && text.length < 100) {
                const style = window.getComputedStyle(el);
                const isVisible = style.display !== 'none' && style.visibility !== 'hidden';
                textElements.push({
                    tag: el.tagName,
                    class: el.className,
                    text: text.substring(0, 50),
                    visible: isVisible
                });
            }
        }
        return textElements.slice(0, 10);
        """
        
        elements_with_text = driver.execute_script(js_code2, card)
        for el in elements_with_text:
            visibility = "VISIBLE" if el['visible'] else "HIDDEN"
            print(f"  [{visibility}] <{el['tag']} class='{el['class'][:30]}'>: {repr(el['text'])}")
        
    finally:
        driver.quit()

if __name__ == "__main__":
    asyncio.run(test())
