# prohousekeepers_requests_bs.py
import requests, time, csv, json, re
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

BASE = "https://prohousekeepers.com"
HEADERS = {"User-Agent":"MyScraper/1.0 (+https://your-site.example)"}
SKIP_KEYWORDS = ["locations","cleaning-tips","tips","areas"]

def should_skip(url):
    p = urlparse(url).path.lower()
    return any(k in p for k in SKIP_KEYWORDS)

def get_internal_links(html):
    s = BeautifulSoup(html, "html.parser")
    links = set()
    for a in s.find_all("a", href=True):
        href = a['href']
        if href.startswith("http") and "prohousekeepers.com" not in href: continue
        full = href if href.startswith("http") else urljoin(BASE, href)
        if should_skip(full): continue
        links.add(full.split('#')[0].rstrip('/'))
    return links

def remove_blocked_sections(soup):
    for h in soup.find_all(re.compile("^h[1-6]$")):
        t = h.get_text(strip=True).lower()
        if "locations" in t or "cleaning tips" in t or "tips" in t:
            # remove heading and following siblings until next heading
            nxt = h.find_next_sibling()
            while nxt and not (nxt.name and re.match("^h[1-6]$", nxt.name)):
                to_rm = nxt
                nxt = nxt.find_next_sibling()
                to_rm.decompose()
            h.decompose()
    return soup

resp = requests.get(BASE, headers=HEADERS, timeout=15)
resp.raise_for_status()
links = get_internal_links(resp.text)
links.add(BASE)
results = []
for url in sorted(links):
    try:
        if should_skip(url): continue
        r = requests.get(url, headers=HEADERS, timeout=15)
        r.raise_for_status()
        s = BeautifulSoup(r.text, "html.parser")
        s = remove_blocked_sections(s)
        title = s.title.string if s.title else ""
        meta = s.find("meta", {"name":"description"})
        meta_desc = meta['content'] if meta and meta.has_attr('content') else ""
        images = [img.get('src') for img in s.find_all('img') if img.get('src')]
        text = s.get_text("\n", strip=True)[:2000]
        results.append({
            "url": url, "title": title, "meta_description": meta_desc,
            "images": images[:8], "text_snippet": text[:500]
        })
        time.sleep(1.2)
    except Exception as e:
        print("ERR", url, e)

with open("prohousekeepers_all.json","w",encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)
# save csv
keys = ["url","title","meta_description","images","text_snippet"]
with open("prohousekeepers_all.csv","w",encoding="utf-8",newline='') as f:
    import csv
    w = csv.writer(f)
    w.writerow(keys)
    for r in results:
        w.writerow([r.get(k,"") if k!="images" else " | ".join(r.get("images",[])) for k in keys])
print("Saved json and csv.")
