import os
import re
import time
from pathlib import Path

import pandas as pd
import undetected_chromedriver as uc
from bs4 import BeautifulSoup

OUTPUT_CSV = "data/swappa_scrapped/swappa_scrapped.csv"


def extract_sales_from_price_page(html_text, model_slug):
    soup = BeautifulSoup(html_text, "html.parser")
    records = []
    tables = soup.find_all("table")

    for table in tables:
        caption = table.find("caption")
        caption_text = caption.get_text(strip=True).lower() if caption else ""

        if "sales" in caption_text or any(
            "condition" in th.get_text().lower() for th in table.find_all("th")
        ):
            rows = (
                table.find("tbody").find_all("tr")
                if table.find("tbody")
                else table.find_all("tr")
            )
            for row in rows:
                cols = [td.get_text(strip=True) for td in row.find_all("td")]
                if len(cols) == 5:
                    date, condition, carrier, storage, price = cols
                elif len(cols) == 4:
                    date, condition, storage, price = cols
                    carrier = "Unlocked"
                else:
                    continue

                clean_price = (
                    float(re.sub(r"[^\d.]", "", price))
                    if re.search(r"\d", price)
                    else None
                )
                clean_storage = (
                    int(re.search(r"\d+", storage).group())
                    if re.search(r"\d+", storage)
                    else None
                )

                if clean_price is not None:
                    records.append(
                        {
                            "model": model_slug,
                            "sale_date": date,
                            "condition": condition,
                            "carrier": carrier,
                            "storage_gb": clean_storage,
                            "price_usd": clean_price,
                        }
                    )
    return records


def main():
    target_models_path = "data/phone_list.csv"

    target_models_df = pd.read_csv(target_models_path, index_col=0)
    target_models = target_models_df["0"].astype(str).tolist()
    # Check which models are already scraped if resuming
    scraped_already = set()
    if os.path.exists(OUTPUT_CSV):
        existing_df = pd.read_csv(OUTPUT_CSV)
        if "model" in existing_df.columns:
            scraped_already = set(existing_df["model"].unique())
            print(f"Resuming run. {len(scraped_already)} models already scraped.")

    options = uc.ChromeOptions()
    driver = uc.Chrome(options=options)
    try:
        for idx, model in enumerate(target_models, 1):
            if model in scraped_already:
                continue

            url = f"https://swappa.com/prices/{model}"
            driver.get(url)
            time.sleep(2.5)

            # Allow extra time if Turnstile challenge triggers
            if "Just a moment..." in driver.title:
                print(f"[{idx}/{len(target_models)}] Cloudflare waiting on {model}...")
                time.sleep(6)

            records = extract_sales_from_price_page(driver.page_source, model)

            if records:
                df_batch = pd.DataFrame(records)
                # Append immediately to CSV
                Path(OUTPUT_CSV).parent.mkdir(parents=True, exist_ok=True)
                header_needed = not os.path.exists(OUTPUT_CSV)
                df_batch.to_csv(OUTPUT_CSV, mode="a", index=False, header=header_needed)
                print(
                    f"[{idx}/{len(target_models)}] {model}: +{len(records)} sales recorded."
                )
            else:
                print(
                    f"[{idx}/{len(target_models)}] {model}: 0 sales found (or unindexed)."
                )

            # Natural random delay (2.5 - 4.5 sec) to keep rate limits low
            time.sleep(2.5 + (idx % 3))

    finally:
        driver.quit()


if __name__ == "__main__":
    main()
