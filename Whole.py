# prohousekeepers_filtered_scraper.py
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import re, time, json, csv

BASE = "https://prohousekeepers.com"

def clean_sections(html):
    soup = BeautifulSoup(html, "html.parser")
    # Remove any section with headings containing unwanted keywords
    for h in soup.find_all(re.compile("^h[1-6]$")):
        txt = h.get_text(strip=True).lower()
        if "cleaning tips" in txt or "tips" in txt or "locations" in txt or "areas we serve" in txt:
            # remove this heading and its content block
            section = h.find_parent(["section","div"]) or h
            section.decompose()
    return soup

def scrape_site():
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(user_agent="ScraperBot/1.0 (+your-site)")
        page.goto(BASE, timeout=30000)
        page.wait_for_load_state("networkidle")

        # collect links from homepage
        links = set()
        for a in page.query_selector_all("a[href]"):
            href = a.get_attribute("href")
            if not href: continue
            if href.startswith("https") and "prohousekeepers.com" not in href: continue
            url = href if href.startswith("https") else urljoin(BASE, href)
            links.add(url.split("#")[0].rstrip("/"))

        links.add(BASE)  # ensure homepage included
        links = sorted(links)

        for url in links:
            try:
                page.goto(url, timeout=30000)
                page.wait_for_load_state("networkidle")
                html = page.content()
                cleaned = clean_sections(html)
                title = page.title()
                meta = page.query_selector("meta[name='description']")
                meta_desc = meta.get_attribute("content") if meta else ""
                text = cleaned.get_text("\n", strip=True)[:1000]
                results.append({
                    "url": url,
                    "title": title,
                    "meta_description": meta_desc,
                    "text_snippet": text
                })
                time.sleep(1.2)
            except Exception as e:
                print("ERR:", url, e)

        browser.close()

    # Save JSON
    with open("prohousekeepers_filtered.json", "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    # Save CSV
    with open("prohousekeepers_filtered.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["url","title","meta_description","text_snippet"])
        writer.writeheader()
        writer.writerows(results)

    print(f"✅ Scraping complete: {len(results)} pages saved (without Cleaning Tips & Locations sections)")

if __name__ == "__main__":
    scrape_site()
