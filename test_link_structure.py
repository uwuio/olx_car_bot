#!/usr/bin/env python3
"""
Deep dive into link structure to find title.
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
        print(f"Opening: {url[:80]}...")
        driver.get(url)
        
        wait = WebDriverWait(driver, PAGE_WAIT_TIMEOUT)
        wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, SEL_CARD)))
        
        cards = driver.find_elements(By.CSS_SELECTOR, SEL_CARD)
        print(f"\nFound {len(cards)} cards. Deep inspection of card #1:\n")
        
        card = cards[0]
        print("="*80)
        print("LINK ELEMENT STRUCTURE")
        print("="*80)
        
        link = card.find_element(By.TAG_NAME, "a")
        
        # Get the outer HTML
        outer_html = link.get_attribute("outerHTML")
        print(f"\nOuter HTML (first 500 chars):\n{outer_html[:500]}\n")
        
        # Get inner HTML
        inner_html = link.get_attribute("innerHTML")
        print(f"Inner HTML (first 500 chars):\n{inner_html[:500]}\n")
        
        # Look for all text nodes, span, p, h6, div inside link
        print("\n" + "="*80)
        print("CONTENT INSIDE LINK")
        print("="*80)
        
        # Get all child elements
        try:
            children = link.find_elements(By.CSS_SELECTOR, "*")
            print(f"\nFound {len(children)} child elements:")
            for i, child in enumerate(children[:5]):
                tag = child.tag_name
                text = child.text.strip()
                print(f"  [{i}] <{tag}>: {repr(text[:60])}")
        except:
            pass
        
        # Try specific selectors
        print("\n" + "-"*80)
        print("Looking for title-like elements:")
        
        selectors = [
            ("h6", "By tag h6"),
            ("span", "First span"),
            ("p", "First p"),
            ("div[class*='title']", "Div with title in class"),
            ("div[class*='name']", "Div with name in class"),
            ("a > span:first-child", "First span child of link"),
            ("a > div:first-child", "First div child of link"),
        ]
        
        for selector, desc in selectors:
            try:
                elem = link.find_element(By.CSS_SELECTOR, selector)
                text = elem.text.strip()
                if text:
                    print(f"  FOUND {desc}: {repr(text[:60])}")
                else:
                    print(f"  EMPTY {desc}: (no text)")
            except Exception as e:
                print(f"  NOT_FOUND {desc}: {type(e).__name__}")
        
        # Try JavaScript execution to get text
        print("\n" + "-"*80)
        print("JavaScript-based extraction:")
        
        js_code = """
        const link = arguments[0];
        return {
            innerText: link.innerText,
            textContent: link.textContent,
            title_attr: link.getAttribute('title'),
            data_attrs: {
                'data-title': link.getAttribute('data-title'),
                'data-name': link.getAttribute('data-name'),
            },
            first_h6: link.querySelector('h6')?.innerText,
            first_span: link.querySelector('span')?.innerText,
        };
        """
        
        result = driver.execute_script(js_code, link)
        for key, value in result.items():
            if isinstance(value, dict):
                print(f"  {key}:")
                for k, v in value.items():
                    print(f"    {k}: {repr(v)}")
            else:
                print(f"  {key}: {repr(value[:60] if isinstance(value, str) and value else value)}")
        
    finally:
        driver.quit()

if __name__ == "__main__":
    asyncio.run(test())
