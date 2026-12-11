import re
import time
from typing import Callable

import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


def _build_driver(headless: bool = True) -> webdriver.Chrome:
    options = Options()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    return webdriver.Chrome(options=options)


def _extract_number(text: str | None) -> float | None:
    if not text:
        return None
    digits = re.sub(r"[^\d]", "", str(text))
    return float(digits) if digits else None


def scrape_dakar_auto(
    start_page: int = 1,
    end_page: int = 2,
    headless: bool = True,
    progress_callback: Callable[[float, str], None] | None = None,
) -> pd.DataFrame:
    driver = _build_driver(headless=headless)
    rows = []
    total_pages = max(1, end_page - start_page + 1)

    try:
        for idx, page_num in enumerate(range(start_page, end_page + 1), start=1):
            url = f"https://dakar-auto.com/senegal/voitures-4?&page={page_num}"
            if progress_callback:
                progress_callback((idx - 1) / total_pages, f"Scraping Dakar-Auto page {page_num}...")

            driver.get(url)
            WebDriverWait(driver, 15).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            time.sleep(1.5)

            cards = driver.find_elements(By.CSS_SELECTOR, "div.listing-card, article, .ad-item")
            if not cards:
                continue

            for card in cards:
                full_text = card.text.strip()
                lines = [ln.strip() for ln in full_text.splitlines() if ln.strip()]
                title = lines[0] if lines else ""
                parts = title.split()

                brand = parts[0] if len(parts) > 0 else None
                model = " ".join(parts[1:-1]) if len(parts) > 2 else (parts[1] if len(parts) > 1 else None)

                year_match = re.search(r"\b(19[89]\d|20[0-2]\d)\b", full_text)
                year = float(year_match.group(1)) if year_match else None

                price_match = re.search(r"([\d\s.,]+)\s*(?:FCFA|CFA)", full_text, re.IGNORECASE)
                price = _extract_number(price_match.group(1)) if price_match else None

                km_match = re.search(r"([\d\s.,]+)\s*km", full_text, re.IGNORECASE)
                mileage = _extract_number(km_match.group(1)) if km_match else None

                lower_txt = full_text.lower()
                condition = "Neuf" if "neuf" in lower_txt or "new" in lower_txt else "Occasion"
                transmission = (
                    "Automatique"
                    if "auto" in lower_txt
                    else ("Manuelle" if "manu" in lower_txt else None)
                )
                fuel_type = (
                    "Diesel"
                    if "diesel" in lower_txt
                    else ("Essence" if "essence" in lower_txt or "petrol" in lower_txt else None)
                )

                imgs = card.find_elements(By.TAG_NAME, "img")
                image_url = None
                for im in imgs:
                    src = im.get_attribute("src") or im.get_attribute("data-src")
                    if src and src.startswith("http"):
                        image_url = src
                        break

                rows.append(
                    {
                        "brand": brand,
                        "model": model,
                        "year": year,
                        "condition": condition,
                        "price": price,
                        "mileage": mileage,
                        "transmission": transmission,
                        "fuel-type": fuel_type,
                        "owner": None,
                        "image_url": image_url,
                        "vehicle_category": None,
                    }
                )
    finally:
        driver.quit()

    df = pd.DataFrame(rows)
    if not df.empty:
        df = df.drop_duplicates(subset=["brand", "model", "year", "price"]).reset_index(drop=True)
    return df


def scrape_gaaraas(
    start_page: int = 1,
    end_page: int = 5,
    headless: bool = True,
    progress_callback: Callable[[float, str], None] | None = None,
) -> pd.DataFrame:
    end_page = min(end_page, 100)
    driver = _build_driver(headless=headless)
    rows = []
    total_pages = max(1, end_page - start_page + 1)

    try:
        for idx, page_num in enumerate(range(start_page, end_page + 1), start=1):
            url = f"https://www.gaaraas.com/fr/users/dakar-auto?page={page_num}"
            if progress_callback:
                progress_callback((idx - 1) / total_pages, f"Scraping Gaaraas page {page_num}...")

            driver.get(url)
            WebDriverWait(driver, 15).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            time.sleep(1.5)

            cards = driver.find_elements(By.CSS_SELECTOR, "div.card, article, .listing, .vehicle-card")
            if not cards:
                continue

            for card in cards:
                full_text = card.text.strip()
                lines = [ln.strip() for ln in full_text.splitlines() if ln.strip()]
                title = lines[0] if lines else ""
                parts = title.split()

                zbrand = parts[0] if len(parts) > 0 else None
                model = " ".join(parts[1:]) if len(parts) > 1 else None

                year_match = re.search(r"\b(19[89]\d|20[0-2]\d)\b", full_text)
                year = float(year_match.group(1)) if year_match else None

                price_match = re.search(r"([\d\s.,]+)\s*(?:FCFA|CFA)", full_text, re.IGNORECASE)
                price = _extract_number(price_match.group(1)) if price_match else None

                km_match = re.search(r"([\d\s.,]+)\s*km", full_text, re.IGNORECASE)
                mileage = _extract_number(km_match.group(1)) if km_match else None

                lower_txt = full_text.lower()
                gearbox = (
                    "Automatique"
                    if "auto" in lower_txt
                    else ("Manuelle" if "manu" in lower_txt else None)
                )
                region = "Dakar" if "dakar" in lower_txt else None

                rows.append(
                    {
                        "zbrand": zbrand,
                        "model": model,
                        "year": year,
                        "price": price,
                        "mileage": mileage,
                        "gearbox-type": gearbox,
                        "region-of-sale": region,
                    }
                )
    finally:
        driver.quit()

    df = pd.DataFrame(rows)
    if not df.empty:
        df = df.drop_duplicates(subset=["zbrand", "model", "year", "price"]).reset_index(drop=True)
    return df