import time
from pathlib import Path

import pandas as pd
import undetected_chromedriver as uc
from bs4 import BeautifulSoup

save_path = "data/phone_list.csv"


def get_top_model_slugs(num_pages=2):
    options = uc.ChromeOptions()
    driver = uc.Chrome(options=options)
    slugs = []

    try:
        for page in range(1, num_pages + 1):
            url = f"https://swappa.com/catalog/type/phone?page={page}"
            driver.get(url)
            time.sleep(4)

            soup = BeautifulSoup(driver.page_source, "html.parser")
            cards = soup.find_all("div", class_="card card_product")
            for card in cards:
                sku_meta = card.find("meta", itemprop="sku")
                if sku_meta and sku_meta.get("content"):
                    slugs.append(sku_meta["content"])

            print(f"Collected {len(slugs)} models so far...")
    finally:
        driver.quit()

    return list(dict.fromkeys(slugs))


def main():

    existing_file = Path(save_path)

    if existing_file.exists():
        print("Phone list already downloaded.")
        return

    # Collects 150~ models from the first 4 pages
    target_models = get_top_model_slugs(num_pages=6)
    print("Total models targeted:", len(target_models))

    phone_df = pd.DataFrame(data=target_models)
    Path(save_path).parent.mkdir(exist_ok=True, parents=True)
    phone_df.to_csv(save_path)
    print(f"Saved model list to: {save_path}")


if __name__ == "__main__":
    main()
