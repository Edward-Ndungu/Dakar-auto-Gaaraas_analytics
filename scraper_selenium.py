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
    """Builds a local Chrome WebDriver configured to avoid headless bot blocking."""
    options = Options()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    )
    return webdriver.Chrome(options=options)


def _extract_number(text: str | None) -> float | None:
    """Extracts a clean float from strings like 'CFA 3 800 000' or '182\u202f000 km'."""
    if not text:
        return None
    # Remove spaces, narrow no-break spaces, and keep digits
    digits = re.sub(r"[^\d]", "", str(text))
    return float(digits) if digits else None


def scrape_dakar_auto(
    start_page: int = 1,
    end_page: int = 2,
    headless: bool = True,
    progress_callback: Callable[[float, str], None] | None = None,
) -> pd.DataFrame:
    """Scrapes Dakar-Auto listings safely without positional split bugs or dropped cards."""
    driver = _build_driver(headless=headless)
    rows = []
    total_pages = max(1, end_page - start_page + 1)

    try:
        for idx, page_num in enumerate(range(start_page, end_page + 1), start=1):
            url = f"https://dakar-auto.com/senegal/voitures-4?&page={page_num}"
            if progress_callback:
                progress_callback(
                    (idx - 1) / total_pages, f"Scraping Dakar-Auto page {page_num}..."
                )

            driver.get(url)

            try:
                WebDriverWait(driver, 15).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "div.listing-card"))
                )
            except Exception:
                continue

            time.sleep(1.0)
            containers = driver.find_elements(By.CSS_SELECTOR, "div.listing-card")

            for container in containers:
                # 1. Title: Brand, Model, Year
                try:
                    title_el = container.find_element(
                        By.CSS_SELECTOR, "h2.listing-card__header__title"
                    )
                    title_tokens = title_el.text.strip().split()
                    links = title_el.find_elements(By.TAG_NAME, "a")
                    listing_url = (
                        links[0].get_attribute("href")
                        if links
                        else container.find_element(By.TAG_NAME, "a").get_attribute("href")
                    )
                except Exception:
                    continue

                if not title_tokens:
                    continue

                # Only treat last token as year if it is a valid 4-digit year
                if len(title_tokens) > 1 and re.match(
                    r"^(19[89]\d|20[0-2]\d)$", title_tokens[-1]
                ):
                    year = float(title_tokens[-1])
                    model_tokens = title_tokens[1:-1]
                else:
                    year = None
                    model_tokens = title_tokens[1:]

                brand = title_tokens[0]
                model = " ".join(model_tokens) if model_tokens else None

                # 2. Category & Condition
                try:
                    cat_tokens = container.find_element(
                        By.CSS_SELECTOR, "h4.listing-card__header__category"
                    ).text.strip().split()
                    if cat_tokens and cat_tokens[-1].lower() in ("occasion", "neuf", "venant"):
                        condition = cat_tokens[-1]
                        vehicle_category = " ".join(cat_tokens[:-1]) or None
                    else:
                        condition = None
                        vehicle_category = " ".join(cat_tokens) or None
                except Exception:
                    condition = None
                    vehicle_category = None

                # 3. Price
                try:
                    price_raw = container.find_element(
                        By.CSS_SELECTOR, "h3.listing-card__header__price"
                    ).text
                    price = _extract_number(price_raw)
                except Exception:
                    price = None

                # 4. Properties (Mileage, Transmission, Fuel) parsed by pattern, not index
                try:
                    props_text = container.find_element(
                        By.CSS_SELECTOR, "div.listing-card__properties"
                    ).text
                except Exception:
                    props_text = ""

                km_match = re.search(r"([\d\s\u202f.,]+)\s*km", props_text, re.IGNORECASE)
                mileage = _extract_number(km_match.group(1)) if km_match else None

                lower_props = props_text.lower()
                if "automatique" in lower_props:
                    transmission = "Automatique"
                elif "manuelle" in lower_props:
                    transmission = "Manuelle"
                else:
                    transmission = None

                if "diesel" in lower_props:
                    fuel_type = "Diesel"
                elif "essence" in lower_props:
                    fuel_type = "Essence"
                elif "hybride" in lower_props:
                    fuel_type = "Hybride"
                elif "electrique" in lower_props or "électrique" in lower_props:
                    fuel_type = "Electrique"
                else:
                    fuel_type = None

                # 5. Owner & Image
                try:
                    owner = container.find_element(
                        By.CSS_SELECTOR, "p.time-author"
                    ).text.strip()
                except Exception:
                    owner = None

                try:
                    image_url = container.find_element(
                        By.CSS_SELECTOR, "img"
                    ).get_attribute("src")
                except Exception:
                    image_url = None

                rows.append(
                    {
                        "listing_url": listing_url,
                        "brand": brand,
                        "model": model,
                        "year": year,
                        "condition": condition,
                        "price": price,
                        "mileage": mileage,
                        "transmission": transmission,
                        "fuel-type": fuel_type,
                        "owner": owner,
                        "image_url": image_url,
                        "vehicle_category": vehicle_category,
                    }
                )
    finally:
        driver.quit()

    df = pd.DataFrame(rows)
    if not df.empty:
        dedup_cols = (
            ["listing_url"]
            if df["listing_url"].notna().any()
            else ["brand", "model", "year", "price", "mileage", "owner"]
        )
        df = df.drop_duplicates(subset=dedup_cols).reset_index(drop=True)
    return df


def scrape_gaaraas(
    start_page: int = 1,
    end_page: int = 2,
    headless: bool = True,
    progress_callback: Callable[[float, str], None] | None = None,
) -> pd.DataFrame:
    """Scrapes Gaaraas Dakar-Auto dealer profile using exact ad-card selectors."""
    end_page = min(end_page, 13)
    driver = _build_driver(headless=headless)
    rows = []
    total_pages = max(1, end_page - start_page + 1)

    try:
        for idx, page_num in enumerate(range(start_page, end_page + 1), start=1):
            url = f"https://www.gaaraas.com/fr/users/dakar-auto?page={page_num}"
            if progress_callback:
                progress_callback(
                    (idx - 1) / total_pages, f"Scraping Gaaraas page {page_num}..."
                )

            driver.get(url)

            try:
                WebDriverWait(driver, 15).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "a.common-ad-card"))
                )
            except Exception:
                continue

            time.sleep(1.5)
            cards = driver.find_elements(By.CSS_SELECTOR, "a.common-ad-card")

            for card in cards:
                try:
                    title_text = card.find_element(
                        By.CSS_SELECTOR, "div.specification-section h4"
                    ).text.strip()
                except Exception:
                    continue

                parts = title_text.split()
                if not parts:
                    continue

                # Handle titles with or without a leading year (e.g. "2012 Peugeot 308" vs "C3 Citroen")
                if re.match(r"^(19[89]\d|20[0-2]\d)$", parts[0]):
                    year = float(parts[0])
                    zbrand = parts[1] if len(parts) > 1 else None
                    model = " ".join(parts[2:]) if len(parts) > 2 else None
                else:
                    year = None
                    zbrand = parts[0] if len(parts) > 0 else None
                    model = " ".join(parts[1:]) if len(parts) > 1 else None

                try:
                    price_raw = card.find_element(By.CSS_SELECTOR, "span.price-wrap").text
                    price = _extract_number(price_raw)
                except Exception:
                    price = None

                try:
                    km_raw = card.find_element(By.CSS_SELECTOR, "div.ad-vehicle-mileage").text
                    mileage = _extract_number(km_raw)
                except Exception:
                    mileage = None

                try:
                    gearbox = card.find_element(By.CSS_SELECTOR, "div.transmission").text.strip()
                except Exception:
                    gearbox = None

                try:
                    region = card.find_element(By.CSS_SELECTOR, "div.location").text.strip()
                except Exception:
                    region = None

                listing_url = card.get_attribute("href")

                rows.append(
                    {
                        "listing_url": listing_url,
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
        dedup_cols = (
            ["listing_url"]
            if df["listing_url"].notna().any()
            else ["zbrand", "model", "year", "price", "mileage"]
        )
        df = df.drop_duplicates(subset=dedup_cols).reset_index(drop=True)
    return df
