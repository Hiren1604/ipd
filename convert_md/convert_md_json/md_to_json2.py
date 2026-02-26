import os
import re
import json
import yaml

BASE_MD_PATH = r"/Users/khushiparekh/Desktop/Scrapper/markdowns"
OUTPUT_JSON_PATH = r"/Users/khushiparekh/Desktop/Scrapper/case_json"

# ---------- Choose your year range ----------
START_YEAR = 1969     # <-- change as needed
END_YEAR =  1987    # <-- change as needed
# ---------------------------------------------
os.makedirs(OUTPUT_JSON_PATH, exist_ok=True)
# --------- Regex Patterns ---------
LAW_PATTERN = re.compile(
    r"(IPC\s*\d+|CrPC\s*\d+|Evidence Act\s*\d+|Section\s*\d+|Article\s*\d+)"
)
CASE_CITATION_PATTERN = re.compile(
    r"([A-Z][A-Za-z.\s]+ v\. [A-Z][A-Za-z.\s]+)"
)

SECTION_HEADER = re.compile(r"^##\s+(.*)$")

def safe_load_yaml(yaml_text):
    """Fix escape character errors from metadata."""
    yaml_text = yaml_text.replace("\\", "\\\\")
    try:
        return yaml.safe_load(yaml_text)
    except Exception as e:
        print("❌ YAML ERROR:", e)
        return {}

def parse_markdown(md_text):
    """Extract metadata, sections, chunks, legal references."""
    
    # 1. ---------- Extract YAML Metadata ----------
    if md_text.startswith("---"):
        yaml_end = md_text.find("---", 3)
        yaml_block = md_text[3:yaml_end]
        metadata = safe_load_yaml(yaml_block)
        content = md_text[yaml_end + 3:].strip()
    else:
        metadata = {}
        content = md_text

    # 2. ---------- Extract Sections ----------
    lines = content.split("\n")
    sections = []
    current_section = {"name": "Unknown", "chunks": []}

    for line in lines:
        sec_match = SECTION_HEADER.match(line.strip())
        if sec_match:
            if current_section["chunks"]:
                sections.append(current_section)
            current_section = {"name": sec_match.group(1).strip(), "chunks": []}
        else:
            if line.strip():
                current_section["chunks"].append(line.strip())

    sections.append(current_section)

    # 3. ---------- Extract legal sections ----------
    all_laws = list(set(LAW_PATTERN.findall(content)))

    # 4. ---------- Extract case citations ----------
    all_cases = list(set(CASE_CITATION_PATTERN.findall(content)))

    return {
        "case_title": metadata.get("case_title", ""),
        "court": metadata.get("court", ""),
        "date": metadata.get("date", ""),
        "author": metadata.get("author", ""),
        "bench": metadata.get("bench", []),
        "equivalent_citations": metadata.get("equivalent_citations", []),
        "source_file": metadata.get("source_file", ""),

        "laws_mentioned": all_laws,
        "cases_cited": all_cases,
        "sections": sections
    }


def convert_all():
    # Traverse each year folder
    for year_folder in os.listdir(BASE_MD_PATH):
        year_path = os.path.join(BASE_MD_PATH, year_folder)
        if not os.path.isdir(year_path):
            continue
        # Try converting folder name to year
        try:
            year = int(year_folder)
        except:
            print(f"⚠️ Skipping non-year folder: {year_folder}")
            continue
        # Skip years outside the range
        if not (START_YEAR <= year <= END_YEAR):
            print(f"⏭ Skipping {year} (not in range {START_YEAR}-{END_YEAR})")
            continue
        print(f"📌 Processing year folder: {year}")
        # Traverse each month folder inside the year
        for month_folder in os.listdir(year_path):
            month_path = os.path.join(year_path, month_folder)
            if not os.path.isdir(month_path):
                continue
            print(f"   📅 Processing month folder: {month_folder}")
            for md_file in os.listdir(month_path):
                if not md_file.endswith(".md"):
                    continue
                file_path = os.path.join(month_path, md_file)
                print(f"      🔄 Processing {md_file}")
                with open(file_path, "r", encoding="utf-8") as f:
                    md_text = f.read()
                data = parse_markdown(md_text)
                # Output all JSON files into one flat folder
                json_name = f"{year}_{month_folder}_{md_file.replace('.md', '.json')}"
                json_path = os.path.join(OUTPUT_JSON_PATH, json_name)
                with open(json_path, "w", encoding="utf-8") as out:
                    json.dump(data, out, indent=4, ensure_ascii=False)
        print(f"✅ Finished year {year}")


if __name__ == "__main__":
    convert_all()
    print("\n🎉 All markdown files converted into structured JSON (within year range)!")
