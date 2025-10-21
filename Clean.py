import os
import re
from bs4 import BeautifulSoup

INPUT_DIR = "cleaned_scraped_pages"
OUTPUT_DIR = "final_cleaned_content"
os.makedirs(OUTPUT_DIR, exist_ok=True)

def clean_html_content(html_content):
    soup = BeautifulSoup(html_content, "html.parser")

    # 1. Remove unwanted tags & sections
    for selector in [
        "script", "style", "noscript", "svg", "img",  # remove scripts, styles, images
        "nav", "header", "footer", "aside",           # structural chrome
        ".site-header", ".site-footer",               # WordPress common classes
        ".header", ".footer",
        ".menu", ".navbar", ".navigation",
        ".widget", ".sidebar", ".related-posts",
        ".breadcrumb", ".post-meta",
        ".elementor-section",                         # but we'll keep *content inside* below
        "#cookie-notice", ".cookie-banner",
        ".popup", ".modal", ".announcement"
    ]:
        for tag in soup.select(selector):
            tag.decompose()

    # 2. Try to find the MAIN content container
    main_content = None

    # Priority 1: <main> tag
    main_content = soup.find("main")

    # Priority 2: WordPress-style .entry-content
    if not main_content:
        main_content = soup.find("div", class_=re.compile(r"entry-content", re.I))

    # Priority 3: Elementor main content areas
    if not main_content:
        # Find containers that likely hold text
        candidates = soup.find_all("div", class_=re.compile(r"elementor-widget-container|text-editor|content", re.I))
        if candidates:
            # Combine them into one block
            main_content = soup.new_tag("div")
            main_content["class"] = "cleaned-main-content"
            for cand in candidates:
                main_content.append(cand.extract())

    # Priority 4: Fallback to body (but remove known junk)
    if not main_content:
        main_content = soup.body if soup.body else soup

    # 3. Clean inline styles & unnecessary attributes
    for tag in main_content.find_all():
        tag.attrs = {}  # Remove all attributes (class, id, style, etc.)

    # 4. Remove empty tags
    for tag in main_content.find_all():
        if not tag.get_text(strip=True) and not tag.find():
            tag.decompose()

    return str(main_content)

def process_files():
    for filename in os.listdir(INPUT_DIR):
        if not filename.endswith(".html"):
            continue

        input_path = os.path.join(INPUT_DIR, filename)
        output_path = os.path.join(OUTPUT_DIR, filename.replace(".html", "_clean.html"))

        with open(input_path, "r", encoding="utf-8") as f:
            raw_html = f.read()

        try:
            cleaned_html = clean_html_content(raw_html)
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(cleaned_html)
            print(f"✨ Cleaned: {filename} → {output_path}")
        except Exception as e:
            print(f"⚠️  Error cleaning {filename}: {e}")

if __name__ == "__main__":
    process_files()
    print(f"\n✅ All files cleaned! Check '{OUTPUT_DIR}' folder.")