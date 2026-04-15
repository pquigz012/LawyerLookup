from playwright.sync_api import sync_playwright
import time

laws = [
    ("Cannabis_Control_Act", "https://www.japaneselawtranslation.go.jp/en/laws/view/2594/en"),
    ("Narcotics_Psychotropics_Control_Act", "https://www.japaneselawtranslation.go.jp/en/laws/view/2849/en"),
    ("Firearms_Swords_Control_Act", "https://www.japaneselawtranslation.go.jp/en/laws/view/2962/en"),
    ("Immigration_Control_Act", "https://www.japaneselawtranslation.go.jp/en/laws/view/2701/en"),
    ("Road_Traffic_Act", "https://www.japaneselawtranslation.go.jp/en/laws/view/2962/en"),
    ("Customs_Act", "https://www.japaneselawtranslation.go.jp/en/laws/view/3007/en"),
]

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()

    for name, url in laws:
        print(f"Scraping {name}...")
        try:
            page.goto(url, timeout=30000)
            page.wait_for_load_state("networkidle")
            time.sleep(3)
            text = page.inner_text("body")
            with open(f"{name}.txt", "w") as f:
                f.write(text)
            print(f"  Saved {name}.txt ({len(text)} chars)")
        except Exception as e:
            print(f"  Failed: {e}")
        time.sleep(2)

    browser.close()
print("Done!")
