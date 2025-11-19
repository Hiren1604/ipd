from selenium import webdriver
from selenium.webdriver.common.by import By
import time
import re
import os
import random
import subprocess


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


# === Scraping Setup ===
pattern = re.compile(r".*/(\d+)/.*")
year = 1954
output_dir = f"data/{year}"
os.makedirs(output_dir, exist_ok=True)


# === Main Loop ===
for i in range(0, 20):
    print(f"\n=== PAGE {i} | Cloudflare WARP Reconnect Script ===")
    
    old_ip = get_ip()
    print(f"[*] Current IP: {old_ip}")
    
    new_ip = reconnect_warp_until_new_ip(old_ip)
    print(f"[✓] Using IP: {new_ip}\n")

    # Start a new browser for each page
    driver = webdriver.Chrome()
    driver.get(f"https://indiankanoon.org/search/?formInput=doctypes%3A%20supremecourt%20year%3A%20{year}&pagenum={i}")
    
    id_queue = []
    elems = driver.find_elements(By.CLASS_NAME, "result_title")
    for elem in elems:
        link = elem.find_element(By.TAG_NAME, "a").get_attribute("href")
        match = pattern.match(link)
        if match:
            id_queue.append(match.group(1))

    print(f"[*] Found {len(id_queue)} judgments on page {i}.")

    for doc_id in id_queue:
        driver.get(f"https://indiankanoon.org/doc/{doc_id}")
        time.sleep(random.randint(1, 2))
        try:
            data = driver.find_element(By.CLASS_NAME, "judgments")
            with open(f"{output_dir}/{year}_{i}_{doc_id}.html", "w", encoding="utf-8") as f:
                f.write(data.get_attribute("outerHTML"))
            print(f"[+] Saved judgment {doc_id}")
        except Exception as e:
            print(f"[!] Error fetching {doc_id}: {e}")
            continue

    driver.quit()
    print(f"[✓] Completed page {i}, browser closed.")
    print("-" * 60)
