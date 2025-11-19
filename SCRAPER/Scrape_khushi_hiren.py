from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
import time
import re
import os
import random
import subprocess
from datetime import datetime

# === Utility Functions ===

def run_cmd(cmd):
    """Run a shell command and return its output as text."""
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return result.stdout.strip()

def get_ip():
    """Return current public IP."""
    ip = run_cmd("curl -s ifconfig.me")
    return ip

def reconnect_warp_until_new_ip(old_ip, max_attempts=5):
    """Reconnect WARP until a new IP is assigned (or max_attempts reached)."""
    attempt = 1
    while attempt <= max_attempts:
        print(f"[*] Attempt {attempt}: Reconnecting WARP...")
        run_cmd("warp-cli disconnect")
        time.sleep(10)
        run_cmd("warp-cli connect")
        time.sleep(10)

        new_ip = get_ip()
        print(f"Old IP: {old_ip} | New IP: {new_ip}")

        if new_ip and new_ip != old_ip:
            print(f"[✓] Got a new IP after {attempt} attempt(s).")
            return new_ip
        
        print("[!] IP did not change, retrying...")
        attempt += 1

    print("[⚠️] Reached max attempts — IP did not change.")
    return new_ip


# === Regex for judgment ID ===
pattern = re.compile(r".*/(\d+)/.*")

# === Month mapping ===
months = [
    ("01", "January"), ("02", "February"), ("03", "March"),
    ("04", "April"), ("05", "May"), ("06", "June"),
    ("07", "July"), ("08", "August"), ("09", "September"),
    ("10", "October"), ("11", "November"), ("12", "December")
]

# === User Input for Start Point ===
print("\n=== Supreme Court Judgment Scraper ===\n")
while True:
    try:
        start_year = int(input("Enter the starting year (e.g., 1971): "))
        if start_year < 1947 or start_year > 2025:
            raise ValueError
        break
    except ValueError:
        print("❌ Invalid year! Please enter a valid year between 1947 and 2025.")

month_names = [m[1] for m in months]
while True:
    start_month = input("Enter the starting month (e.g., August): ").capitalize()
    if start_month in month_names:
        break
    print("❌ Invalid month! Please enter a valid month name (e.g., January, February, ...).")

start_month_index = month_names.index(start_month)

# === Confirmation Step ===
print("\n--------------------------------------")
print(f" You have selected: {start_month} {start_year}")
print(f" Scraping will continue until December 1987.")
print("--------------------------------------")
input("Press ENTER to start scraping or Ctrl+C to cancel...")

# === Headless Chrome Setup ===
chrome_options = Options()
chrome_options.add_argument("--headless=new")
chrome_options.add_argument("--no-sandbox")
chrome_options.add_argument("--disable-dev-shm-usage")

# === Main Scraping Loop ===
for year in range(start_year, 1988):  # Up to 1987
    print(f"\n================ YEAR {year} ================\n")

    # If first year → start from user’s chosen month
    start_index = start_month_index if year == start_year else 0
    for month_num, month_name in months[start_index:]:
        print(f"\n====== {month_name} {year} ======\n")

        output_dir = f"data/{year}/{month_num}_{month_name}"
        os.makedirs(output_dir, exist_ok=True)

        for page in range(0, 5):  # Adjust as needed
            print(f"\n=== YEAR {year} | MONTH {month_name} | PAGE {page} ===")

            old_ip = get_ip()
            print(f"[*] Current IP: {old_ip}")
            new_ip = reconnect_warp_until_new_ip(old_ip)
            print(f"[✓] Using IP: {new_ip}\n")

            driver = webdriver.Chrome(options=chrome_options)

            url = f"https://indiankanoon.org/search/?formInput=doctypes%3A%20supremecourt%20year%3A%20{year}%20month%3A%20{month_name}&pagenum={page}"
            driver.get(url)

            id_queue = []
            elems = driver.find_elements(By.CLASS_NAME, "result_title")
            for elem in elems:
                link = elem.find_element(By.TAG_NAME, "a").get_attribute("href")
                match = pattern.match(link)
                if match:
                    id_queue.append(match.group(1))

            print(f"[*] Found {len(id_queue)} judgments on page {page}.")

            for doc_id in id_queue:
                try:
                    driver.get(f"https://indiankanoon.org/doc/{doc_id}")
                    time.sleep(random.randint(2, 4))

                    data = driver.find_element(By.CLASS_NAME, "judgments")
                    with open(f"{output_dir}/{year}_{month_num}_{page}_{doc_id}.html", "w", encoding="utf-8") as f:
                        f.write(data.get_attribute("outerHTML"))
                    print(f"[+] Saved judgment {doc_id}")
                except Exception as e:
                    print(f"[!] Error fetching {doc_id}: {e}")
                    continue

            driver.quit()
            print(f"[✓] Completed {month_name} {year} page {page}.")
            print("-" * 60)
