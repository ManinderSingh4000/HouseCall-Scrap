import os
import asyncio
import aiohttp
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
import re

# === CONFIG ===
START_URL = "https://prohousekeepers.com/"
DOMAIN = "prohousekeepers.com"
OUTPUT_DIR = "cleaned_scraped_pages"

EXCLUDE_PATHS = [
    "/cleaning-tips/",
    "/locations/",
    "/author/",
    "/tag/",
    "/category/",
    "/careers",
    "/privacy-policy",
    "/terms",
    "/sitemap",
]

# === SETUP ===
os.makedirs(OUTPUT_DIR, exist_ok=True)
visited_urls = set()
urls_to_scrape = asyncio.Queue()

# === HELPERS ===
def is_valid_url(url):
    parsed = urlparse(url)
    if parsed.netloc != DOMAIN:
        return False
    path = parsed.path.lower()
    for excl in EXCLUDE_PATHS:
        if excl in path:
            return False
    return True

def normalize_url(url):
    # Remove fragments and query for deduplication
    parsed = urlparse(url)
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path.rstrip('/')}"

def make_filename(url):
    parsed = urlparse(url)
    path = parsed.path.strip("/").replace("/", "_") or "home"
    return f"{path}.html"

# === SCRAPER + LINK EXTRACTOR ===
async def fetch_page(session, url):
    try:
        async with session.get(url, timeout=15) as response:
            if response.status != 200:
                return None
            content = await response.text()
            return content
    except Exception as e:
        print(f"❌ Failed to fetch {url}: {e}")
        return None

async def scrape_and_extract_links(session, url):
    print(f"🔍 Scraping: {url}")
    html = await fetch_page(session, url)
    if not html:
        return []

    # Save the raw (but relevant) page
    filename = make_filename(url)
    filepath = os.path.join(OUTPUT_DIR, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"✅ Saved: {filepath}")

    # Parse links
    soup = BeautifulSoup(html, "html.parser")
    found_links = []
    for link in soup.find_all("a", href=True):
        full_url = urljoin(url, link["href"])
        normalized = normalize_url(full_url)
        if is_valid_url(full_url) and normalized not in visited_urls:
            visited_urls.add(normalized)
            found_links.append(normalized)
    return found_links

async def worker(session, name):
    while True:
        url = await urls_to_scrape.get()
        if url is None:
            break
        new_links = await scrape_and_extract_links(session, url)
        for link in new_links:
            await urls_to_scrape.put(link)
        urls_to_scrape.task_done()

async def main():
    visited_urls.add(normalize_url(START_URL))
    await urls_to_scrape.put(START_URL)

    connector = aiohttp.TCPConnector(limit=20, limit_per_host=5)
    timeout = aiohttp.ClientTimeout(total=30)
    
    async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
        # Start 5 concurrent workers
        workers = [asyncio.create_task(worker(session, f"Worker-{i}")) for i in range(5)]
        
        # Wait until all tasks are done
        await urls_to_scrape.join()
        
        # Stop workers
        for _ in workers:
            await urls_to_scrape.put(None)
        await asyncio.gather(*workers)

    print(f"\n🎉 Done! Scraped {len(visited_urls)} pages (excluding cleaning tips & locations).")

if __name__ == "__main__":
    asyncio.run(main())