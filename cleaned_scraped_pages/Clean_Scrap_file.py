import re
import os
from concurrent.futures import ProcessPoolExecutor, as_completed

# --- Cleaning Function ---
def clean_html(file_path, output_dir="cleaned_files"):
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            html = f.read()

        # 1. Remove WordPress plugin CSS/JS references
        html = re.sub(r'<link[^>]+wp-content/plugins[^>]+>', '', html)
        html = re.sub(r'<script[^>]+wp-content/plugins[^>]+></script>', '', html)

        # 2. Remove WordPress meta tags
        html = re.sub(r'<meta name="generator"[^>]+>', '', html)
        html = re.sub(r'<link rel="https://api.w.org/".*?>', '', html)

        # 3. Remove PHP code
        html = re.sub(r'<\?php.*?\?>', '', html, flags=re.DOTALL)

        # 4. Remove shortcodes like [contact-form-7 id="123" title="Contact form 1"]
        html = re.sub(r'\[.*?\]', '', html)

        # 5. Remove WordPress classes
        html = re.sub(r'\bwp-[\w-]+\b', '', html)
        html = re.sub(r'\bpage-[\w-]+\b', '', html)

        # --- Save Cleaned HTML ---
        os.makedirs(output_dir, exist_ok=True)
        cleaned_file = os.path.join(output_dir, os.path.basename(file_path))

        with open(cleaned_file, "w", encoding="utf-8") as f:
            f.write(html)

        return f"✅ Cleaned: {os.path.basename(file_path)}"

    except Exception as e:
        return f"❌ Error in {file_path}: {e}"


# --- Parallel Cleaner ---
def clean_all_html_in_current_folder(output_dir="cleaned_files", max_workers=8):
    # Find all .html files in the same folder as this script
    current_dir = os.getcwd()
    files = [f for f in os.listdir(current_dir) if f.endswith(".html")]

    if not files:
        print("⚠️ No HTML files found in current directory.")
        return

    print(f"🚀 Cleaning {len(files)} HTML files using {max_workers} workers...")

    with ProcessPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(clean_html, os.path.join(current_dir, f), output_dir): f
            for f in files
        }

        for future in as_completed(futures):
            print(future.result())

    print("\n✨ All files cleaned successfully! ✨")


if __name__ == "__main__":
    clean_all_html_in_current_folder(max_workers=8)
