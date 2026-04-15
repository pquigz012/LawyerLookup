import requests
from bs4 import BeautifulSoup
import time
from urllib.parse import urljoin
from save_law import save_law

BASE = "https://law.justia.com"
START_URL = BASE + "/codes/georgia/title-40/"

HEADERS = {
    "User-Agent": "Mozilla/5.0"
}

visited = set()


def get_links(url):
    r = requests.get(url, headers=HEADERS)
    soup = BeautifulSoup(r.text, "html.parser")

    links = []

    for a in soup.find_all("a", href=True):
        href = a["href"]

        # Normalize URL
        full_url = urljoin(BASE, href)

        # ONLY keep Georgia law links
        if "/codes/georgia/title-" in full_url:
            links.append(full_url)

    print(f"Found {len(links)} links")
    print(r.status_code)
    print(r.text[:300])
    return list(set(links))


def is_section(url):
    return "/section-" in url


def extract_numbers(url):
    title = chapter = None
    section = None

    parts = url.split("/")
    for p in parts:
        if p.startswith("title-"):
            title = int(p.split("-")[1])
        elif p.startswith("chapter-"):
            chapter = int(p.split("-")[1])
        elif p.startswith("section-"):
            section = p.replace("section-", "")

    return title, chapter, section


def get_law_text(url):
    r = requests.get(url, headers=HEADERS)
    soup = BeautifulSoup(r.text, "html.parser")

    # Try multiple fallback selectors
    content = soup.find("section")

    if not content:
        content = soup.find("div")

    if content:
        return content.get_text(separator="\n").strip()

    return ""


def crawl(url):
    if url in visited:
        return

    visited.add(url)

    print(f"Visiting: {url}")

    try:
        links = get_links(url)

        for link in links:

            # SAVE LAW
            if is_section(link):
                title, chapter, section = extract_numbers(link)

                if not section:
                    continue

                text = get_law_text(link)

                if text:
                    save_law(
                        state="Georgia",
                        title=title,
                        chapter=chapter,
                        section=section,
                        text=text,
                        url=link
                    )

                time.sleep(0.3)

            # KEEP CRAWLING
            elif "/codes/georgia/" in link:
                crawl(link)

    except Exception as e:
        print("Error:", e)


def run():
    print("Starting crawl...")
    crawl(START_URL)


if __name__ == "__main__":
    run()
