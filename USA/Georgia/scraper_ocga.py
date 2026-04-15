#!/usr/bin/env python3
"""
Georgia OCGA Scraper
Pulls from official sources in priority order:
  1. legis.ga.gov JSON API (best - official, structured)
  2. law.georgia.gov HTML (official fallback)
  3. Internet Archive bulk XML (offline backup)
"""

import requests
import json
import time
import os
import re
from pathlib import Path

# ── Config ─────────────────────────────────────────────────────────────────
OUTPUT_DIR = Path("./ocga_laws")
TITLE_TO_SCRAPE = 40          # Set to None to scrape ALL titles
DELAY = 1.0                   # Seconds between requests (be polite)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64; legal-research-bot/1.0)",
    "Accept": "application/json, text/html",
    "Accept-Language": "en-US,en;q=0.9",
}

# ── Strategy 1: legis.ga.gov JSON API ──────────────────────────────────────
BASE_API = "https://www.legis.ga.gov/api/code"

def get_titles():
    """Fetch list of all OCGA titles."""
    url = f"{BASE_API}/titles"
    r = requests.get(url, headers=HEADERS, timeout=15)
    r.raise_for_status()
    return r.json()

def get_chapters(title_num):
    """Fetch chapters for a given title."""
    url = f"{BASE_API}/chapters/{title_num}"
    r = requests.get(url, headers=HEADERS, timeout=15)
    r.raise_for_status()
    return r.json()

def get_sections(title_num, chapter_num):
    """Fetch sections for a given chapter."""
    url = f"{BASE_API}/sections/{title_num}/{chapter_num}"
    r = requests.get(url, headers=HEADERS, timeout=15)
    r.raise_for_status()
    return r.json()

def get_section_text(title_num, chapter_num, section_num):
    """Fetch full text of a specific code section."""
    url = f"{BASE_API}/section/{title_num}/{chapter_num}/{section_num}"
    r = requests.get(url, headers=HEADERS, timeout=15)
    r.raise_for_status()
    return r.json()

def scrape_via_api(title_num):
    """Scrape a full title using the legis.ga.gov JSON API."""
    print(f"\n[API] Scraping Title {title_num}...")
    title_dir = OUTPUT_DIR / f"title_{title_num:02d}"
    title_dir.mkdir(parents=True, exist_ok=True)

    try:
        chapters = get_chapters(title_num)
    except Exception as e:
        print(f"  [!] Failed to get chapters: {e}")
        return False

    for chapter in chapters:
        chap_num = chapter.get("chapterNumber") or chapter.get("number")
        chap_title = chapter.get("title") or chapter.get("name", "")
        print(f"  Chapter {chap_num}: {chap_title}")

        chap_dir = title_dir / f"chapter_{chap_num}"
        chap_dir.mkdir(exist_ok=True)

        # Save chapter metadata
        with open(chap_dir / "chapter_meta.json", "w") as f:
            json.dump(chapter, f, indent=2)

        try:
            sections = get_sections(title_num, chap_num)
        except Exception as e:
            print(f"    [!] Failed to get sections: {e}")
            time.sleep(DELAY)
            continue

        for section in sections:
            sec_num = section.get("sectionNumber") or section.get("number")
            time.sleep(DELAY)

            try:
                sec_data = get_section_text(title_num, chap_num, sec_num)
                fname = chap_dir / f"section_{sec_num}.json"
                with open(fname, "w") as f:
                    json.dump(sec_data, f, indent=2)
                print(f"    ✓ {title_num}-{chap_num}-{sec_num}")
            except Exception as e:
                print(f"    [!] Section {sec_num} failed: {e}")

    return True


# ── Strategy 2: law.georgia.gov HTML (Playwright) ──────────────────────────
def scrape_via_playwright(title_num):
    """Fallback: scrape law.georgia.gov with a real browser."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("[!] Playwright not installed. Run: pip install playwright && playwright install chromium")
        return False

    print(f"\n[Playwright] Scraping Title {title_num} from law.georgia.gov...")
    title_dir = OUTPUT_DIR / f"title_{title_num:02d}"
    title_dir.mkdir(parents=True, exist_ok=True)

    base_url = f"https://law.georgia.gov/laws/ocga/title/{title_num}"

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(user_agent=HEADERS["User-Agent"])

        page.goto(base_url, wait_until="networkidle", timeout=30000)
        time.sleep(2)

        # Find all chapter links
        chapter_links = page.eval_on_selector_all(
            "a[href*='/chapter/']",
            "els => els.map(e => ({href: e.href, text: e.innerText.trim()}))"
        )
        print(f"  Found {len(chapter_links)} chapters")

        for chap in chapter_links:
            chap_href = chap["href"]
            chap_match = re.search(r"/chapter/(\d+)", chap_href)
            if not chap_match:
                continue
            chap_num = chap_match.group(1)
            chap_dir = title_dir / f"chapter_{chap_num}"
            chap_dir.mkdir(exist_ok=True)

            page.goto(chap_href, wait_until="networkidle", timeout=30000)
            time.sleep(DELAY)

            section_links = page.eval_on_selector_all(
                "a[href*='/section/']",
                "els => els.map(e => ({href: e.href, text: e.innerText.trim()}))"
            )

            for sec in section_links:
                sec_href = sec["href"]
                sec_match = re.search(r"/section/([\d\-]+)", sec_href)
                if not sec_match:
                    continue
                sec_id = sec_match.group(1)

                page.goto(sec_href, wait_until="networkidle", timeout=30000)
                time.sleep(DELAY)

                # Extract section content
                try:
                    content = page.inner_text("main") or page.inner_text("body")
                    fname = chap_dir / f"section_{sec_id}.txt"
                    with open(fname, "w") as f:
                        f.write(f"SOURCE: {sec_href}\n\n{content}")
                    print(f"    ✓ Section {sec_id}")
                except Exception as e:
                    print(f"    [!] {sec_id} failed: {e}")

        browser.close()
    return True


# ── Strategy 3: Internet Archive Bulk Download ─────────────────────────────
def download_from_archive():
    """
    Download the full OCGA bulk XML from Internet Archive.
    Current as of August 2024, no restrictions.
    https://archive.org/details/gov.ga.ocga.2024
    """
    print("\n[Archive] Downloading full OCGA from Internet Archive...")
    print("  URL: https://archive.org/download/gov.ga.ocga.2024/")
    print("  This is the official ORA-obtained copy, unrestricted.")
    print()
    print("  Run this in your terminal:")
    print("  pip install internetarchive")
    print("  ia download gov.ga.ocga.2024 --destdir=./ocga_archive/")
    print()
    print("  Or with wget:")
    print("  wget -r -np -nH --cut-dirs=2 https://archive.org/download/gov.ga.ocga.2024/")


# ── Main ───────────────────────────────────────────────────────────────────
def main():
    OUTPUT_DIR.mkdir(exist_ok=True)

    # Determine which titles to scrape
    if TITLE_TO_SCRAPE:
        titles = [TITLE_TO_SCRAPE]
    else:
        print("[*] Fetching all title numbers...")
        try:
            all_titles = get_titles()
            titles = [t.get("titleNumber") or t.get("number") for t in all_titles]
            print(f"  Found {len(titles)} titles: {titles}")
        except Exception as e:
            print(f"[!] Could not fetch title list: {e}")
            # All 56 OCGA titles as fallback
            titles = list(range(1, 57))

    for title_num in titles:
        success = False

        # Try API first
        try:
            success = scrape_via_api(title_num)
        except requests.HTTPError as e:
            print(f"  [!] API returned {e.response.status_code}, trying Playwright...")
        except Exception as e:
            print(f"  [!] API error: {e}, trying Playwright...")

        # Fallback to Playwright
        if not success:
            try:
                success = scrape_via_playwright(title_num)
            except Exception as e:
                print(f"  [!] Playwright also failed: {e}")

        if not success:
            print(f"  [!] Title {title_num} failed all strategies. See archive fallback below.")
            download_from_archive()

        time.sleep(DELAY * 2)  # Extra pause between titles

    print("\n[✓] Done! Laws saved to:", OUTPUT_DIR.resolve())
    print("\nFor a complete offline backup, also run:")
    download_from_archive()


if __name__ == "__main__":
    main()
