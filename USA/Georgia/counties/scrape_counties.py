from playwright.sync_api import sync_playwright
import psycopg2
from datetime import date
import time

# Target specific ordinance chapters that matter most
county_chapters = [
    ("Fulton", [
        ("Offenses", "https://library.municode.com/ga/fulton_county/codes/code_of_ordinances?nodeId=PTIICOORCORE_CH46OF"),
        ("Alcohol", "https://library.municode.com/ga/fulton_county/codes/code_of_ordinances?nodeId=PTIICOORCORE_CH6AL"),
        ("Code Enforcement", "https://library.municode.com/ga/fulton_county/codes/code_of_ordinances?nodeId=PTIICOORCORE_CH22COEN"),
    ]),
    ("Gwinnett", [
        ("Offenses", "https://library.municode.com/ga/gwinnett_county/codes/code_of_ordinances?nodeId=PTIICOOR_CH46OF"),
        ("Alcohol", "https://library.municode.com/ga/gwinnett_county/codes/code_of_ordinances?nodeId=PTIICOOR_CH6AL"),
    ]),
    ("Cobb", [
        ("Offenses", "https://library.municode.com/ga/cobb_county/codes/code_of_ordinances?nodeId=PTIICOOR_CH46OF"),
        ("Alcohol", "https://library.municode.com/ga/cobb_county/codes/code_of_ordinances?nodeId=PTIICOOR_CH6AL"),
    ]),
    ("DeKalb", [
        ("Offenses", "https://library.municode.com/ga/dekalb_county/codes/code_of_ordinances?nodeId=PTIICOOR_CH46OF"),
        ("Alcohol", "https://library.municode.com/ga/dekalb_county/codes/code_of_ordinances?nodeId=PTIICOOR_CH6AL"),
    ]),
]

conn = psycopg2.connect(
    dbname="law_library",
    user="lawuser",
    password="lawpass123",
    host="localhost"
)
cur = conn.cursor()

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()

    for county_name, chapters in county_chapters:
        for chapter_name, url in chapters:
            print(f"Scraping {county_name} County - {chapter_name}...")
            try:
                page.goto(url, timeout=30000)
                page.wait_for_load_state("networkidle")
                time.sleep(4)

                # Try to get the main content area
                try:
                    text = page.inner_text("codify-toc-content")
                except:
                    text = page.inner_text("body")

                if len(text) < 500:
                    print(f"  Too little content ({len(text)} chars) - skipping")
                    continue

                cur.execute("""
                    INSERT INTO statutes
                    (state, county, volume, content, source_file, last_updated, jurisdiction_type)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (
                    "Georgia",
                    county_name,
                    f"{county_name} County - {chapter_name}",
                    text,
                    url,
                    date.today(),
                    "county"
                ))
                conn.commit()

                cur.execute("""
                    UPDATE statutes SET search_vector = to_tsvector('english', content)
                    WHERE volume = %s AND search_vector IS NULL
                """, (f"{county_name} County - {chapter_name}",))
                conn.commit()

                print(f"  Saved {county_name} - {chapter_name} ({len(text)} chars)")

            except Exception as e:
                print(f"  Failed: {e}")
            time.sleep(2)

    browser.close()

cur.close()
conn.close()
print("Done!")
