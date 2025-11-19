import os
from bs4 import BeautifulSoup
import re
from datetime import datetime

def clean_text(text: str) -> str:
    """Normalize whitespace and clean up text."""
    if not text:
        return ""
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def extract_metadata_from_html(soup, source_filename):
    """Extract metadata such as title, date, author, etc."""
    meta = {
        "case_title": "",
        "court": "",
        "date": "",
        "equivalent_citations": "",
        "author": "",
        "bench": [],
        "source_file": source_filename
    }

    # Court name
    court_tag = soup.find("h2", class_="docsource_main")
    if court_tag:
        meta["court"] = clean_text(court_tag.get_text())

    # Case title and date
    title_tag = soup.find("h2", class_="doc_title")
    if title_tag:
        full_title = clean_text(title_tag.get_text())
        meta["case_title"] = full_title

        date_match = re.search(r'on\s+(\d{1,2}\s+\w+,\s*\d{4})', full_title)
        if date_match:
            meta["date"] = date_match.group(1)

    # Equivalent citations
    citations_tag = soup.find("h3", class_="doc_citations")
    if citations_tag:
        meta["equivalent_citations"] = clean_text(
            citations_tag.get_text().replace("Equivalent citations:", "")
        )

    # Author
    author_tag = soup.find("h3", class_="doc_author")
    if author_tag:
        meta["author"] = clean_text(
            author_tag.get_text().replace("Author:", "")
        )

    # Bench
    bench_tag = soup.find("h3", class_="doc_bench")
    if bench_tag:
        bench_text = clean_text(bench_tag.get_text().replace("Bench:", ""))
        meta["bench"] = [b.strip() for b in bench_text.split(",") if b.strip()]

    return meta

def build_yaml_block(meta_dict: dict) -> str:
    """Create a clean YAML metadata header."""
    yaml_lines = ["---"]
    for key, val in meta_dict.items():
        if isinstance(val, list):
            yaml_lines.append(f"{key}: [{', '.join([f'\"{v}\"' for v in val])}]")
        else:
            yaml_lines.append(f'{key}: "{val}"')
    yaml_lines.append("---\n")
    return "\n".join(yaml_lines)

def convert_html_to_markdown_sections(html_content, source_filename):
    """Convert HTML to structured markdown sections for embeddings."""
    soup = BeautifulSoup(html_content, "html.parser")
    meta_info = extract_metadata_from_html(soup, source_filename)
    metadata_block = build_yaml_block(meta_info)

    markdown_sections = []
    current_section = "Introduction"
    section_content = []

    # Grab paragraphs and structural hints
    for tag in soup.find_all(["p", "pre", "blockquote", "h3", "h4"]):
        section_hint = (
            tag.get("data-structure")
            or tag.get("title")
            or tag.find_previous("h3")
        )

        # New section detected
        if section_hint and re.match(r"(Issue|Fact|Conclusion|Precedent|Section|CDiscource)", str(section_hint), re.IGNORECASE):
            if section_content:
                markdown_sections.append(f"## {current_section}\n{''.join(section_content).strip()}\n")
                section_content = []
            current_section = clean_text(str(section_hint))

        text = tag.get_text()
        if text:
            section_content.append(clean_text(text) + "\n\n")

    # Final section
    if section_content:
        markdown_sections.append(f"## {current_section}\n{''.join(section_content).strip()}\n")

    return metadata_block + "\n".join(markdown_sections)

def process_html_files(base_folder):
    """Batch process all HTML files into Markdown with clean structure.
    Auto-detects years and handles both flat and month-based folder structures."""
    parent_dir = os.path.dirname(base_folder.rstrip("/\\"))
    if not parent_dir:
        parent_dir = "."
    output_folder = os.path.join(parent_dir, "markdowns")
    os.makedirs(output_folder, exist_ok=True)

    # Auto-detect all years in the data folder
    if not os.path.exists(base_folder):
        print(f"⚠️ Base folder not found: {base_folder}")
        return

    years = []
    for item in os.listdir(base_folder):
        item_path = os.path.join(base_folder, item)
        if os.path.isdir(item_path) and item.isdigit():
            years.append(item)
    
    years.sort()
    print(f"📅 Found years: {', '.join(years)}")

    for year in years:
        year_folder = os.path.join(base_folder, year)
        print(f"\n📁 Processing year: {year}")
        output_year_folder = os.path.join(output_folder, year)
        os.makedirs(output_year_folder, exist_ok=True)

        # Check if year folder contains month folders or direct HTML files
        items = os.listdir(year_folder)
        has_month_folders = any(
            os.path.isdir(os.path.join(year_folder, item)) and 
            re.match(r'^(0[1-9]|1[0-2])_', item)
            for item in items
        )

        if has_month_folders:
            # Process month-based structure (e.g., 01_January, 02_February)
            print(f"  📂 Month-based structure detected")
            for item in sorted(items):
                item_path = os.path.join(year_folder, item)
                if os.path.isdir(item_path) and re.match(r'^(0[1-9]|1[0-2])_', item):
                    month_folder = item
                    print(f"  📁 Processing month: {month_folder}")
                    output_month_folder = os.path.join(output_year_folder, month_folder)
                    os.makedirs(output_month_folder, exist_ok=True)

                    for file_name in os.listdir(item_path):
                        if not file_name.endswith(".html"):
                            continue

                        input_path = os.path.join(item_path, file_name)
                        output_path = os.path.join(output_month_folder, file_name.replace(".html", ".md"))

                        try:
                            with open(input_path, "r", encoding="utf-8") as f:
                                html_content = f.read()

                            markdown_text = convert_html_to_markdown_sections(html_content, file_name)

                            with open(output_path, "w", encoding="utf-8") as f:
                                f.write(markdown_text)

                            print(f"    ✅ Converted: {file_name}")
                        except Exception as e:
                            print(f"    ❌ Error processing {file_name}: {e}")
        else:
            # Process flat structure (HTML files directly in year folder)
            print(f"  📂 Flat structure detected")
            for file_name in os.listdir(year_folder):
                if not file_name.endswith(".html"):
                    continue

                input_path = os.path.join(year_folder, file_name)
                output_path = os.path.join(output_year_folder, file_name.replace(".html", ".md"))

                try:
                    with open(input_path, "r", encoding="utf-8") as f:
                        html_content = f.read()

                    markdown_text = convert_html_to_markdown_sections(html_content, file_name)

                    with open(output_path, "w", encoding="utf-8") as f:
                        f.write(markdown_text)

                    print(f"  ✅ Converted: {file_name}")
                except Exception as e:
                    print(f"  ❌ Error processing {file_name}: {e}")

if __name__ == "__main__":
    base_folder = "data"
    process_html_files(base_folder)
