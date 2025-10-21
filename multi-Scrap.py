import os
import json
import asyncio
import aiohttp
from urllib.parse import urlparse

OUTPUT_DIR = "scraped_pages"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Read JSON metadata
with open("prohousekeepers_all.json", "r", encoding="utf-8") as f:
    urls_metadata = json.load(f)

urls = [item["url"] for item in urls_metadata if item["url"]]

def make_filename_from_url(url):
    parsed = urlparse(url)
    path = parsed.path.strip("/")

    if not path:  # homepage
        return "home.html"
    else:
        # Replace slashes with underscores for nested paths
        safe_name = path.replace("/", "_")
        return f"{safe_name}.html"

async def fetch_and_save(session, url):
    try:
        async with session.get(url, timeout=30) as resp:
            html = await resp.text()

            filename = make_filename_from_url(url)
            file_path = os.path.join(OUTPUT_DIR, filename)

            with open(file_path, "w", encoding="utf-8") as f:
                f.write(html)

            print(f"✅ Saved {url} -> {file_path}")
    except Exception as e:
        print(f"❌ Error fetching {url}: {e}")

async def run_scraper():
    connector = aiohttp.TCPConnector(limit=10)
    async with aiohttp.ClientSession(connector=connector) as session:
        tasks = [fetch_and_save(session, url) for url in urls]
        await asyncio.gather(*tasks)

if __name__ == "__main__":
    asyncio.run(run_scraper())
