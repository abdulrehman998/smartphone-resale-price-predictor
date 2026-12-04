from pathlib import Path

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[2]


def simple_cleaner(df_raw: pd.DataFrame):
    # Cleaning and tranbsforming
    df_raw = df_raw.drop(columns=["model_name"], errors="ignore")
    df_clean = df_raw.dropna(
        subset=[
            "chipset",
            "ram_capacity",
            "battery_mah",
            "display_size_inches",
            "display_width_px",
            "display_height_px",
            "main_camera_mp",
            "release_year",
            "os_family",
        ]
    ).copy()
    ram_str = df_clean["ram_capacity"].astype(str)
    ram_str = ram_str.str.replace("GB", "", case=False, regex=False)
    ram_str = ram_str.str.replace(r"/[0-9]+", "", case=False, regex=True)
    df_clean["ram_capacity"] = pd.to_numeric(ram_str, errors="coerce")
    df_clean["ram_capacity"] = pd.to_numeric(df_clean["ram_capacity"], errors="coerce")
    df_clean["os_family"] = np.where(
        df_clean["os_family"].str.lower().str.contains(r"ios", case=False, regex=True),
        "ios",
        "android",
    )

    # Rare grouping
    freq = df_clean["chipset"].value_counts()
    pop = freq[freq >= 20].index
    binned_chipset = df_clean["chipset"].where(df_clean["chipset"].isin(pop), "Other")
    df_clean["chipset"] = binned_chipset
    freq = df_clean["make"].value_counts()
    popular_cats = freq[freq >= 20].index

    binned_make = df_clean["make"].where(df_clean["make"].isin(popular_cats), "other")
    df_clean["make"] = binned_make
    freq = df_clean["city"].value_counts()
    pop = freq[freq >= 20].index
    binned_city = df_clean["city"].where(df_clean["city"].isin(pop), "Other")
    df_clean["city"] = binned_city
    return df_clean


def dynamic_relative_cleaning(df: pd.DataFrame) -> pd.DataFrame:
    """
    Cleans raw smartphone classifieds records dynamically without static year bounds.
    Removes installment down payments, accessories, placeholder prices, and
    erroneous spec-merges (e.g. virtual RAM on entry-level phones).
    """
    df = df.copy()

    df["listing_date"] = pd.to_datetime(df["listing_date"], errors="coerce")

    # 1. Parse timestamps and numeric types cleanly
    listing_dt = pd.to_datetime(df["listing_date"], errors="coerce")
    release_yr = pd.to_numeric(df["release_year"], errors="coerce")
    price = pd.to_numeric(df["price_pkr"], errors="coerce")
    ram = pd.to_numeric(
        df.get("ram_capacity", pd.Series(np.nan, index=df.index)), errors="coerce"
    )

    # 2. Dynamic continuous device age
    df["device_age"] = (listing_dt.dt.year - release_yr).clip(lower=0)

    # 3. Filter placeholder and dummy prices (e.g., 99999, 12345, 11111)
    placeholder_prices = {99999, 12345, 123456, 11111, 22222, 33333, 44444, 55555}
    is_placeholder = price.isin(placeholder_prices) | (price % 11111 == 0)

    # 4. Removing bogus ads / scam ads / installment traps by removing impossible ram to price ratios
    # A phone <= 22,000 PKR cannot physically have 6GB, 8GB, or 12GB physical RAM
    # A phone <= 28,000 PKR cannot physically have >= 12GB RAM
    impossible_ram_budget = ((price <= 22000) & (ram >= 6.0)) | (
        (price <= 28000) & (ram >= 12.0)
    )

    # 5. Dynamic Apple / Premium Floor
    # Apple devices age 0-1 (current) or 1-2 (near) cannot drop below absolute market thresholds
    is_apple = df["make"].astype(str).str.lower().str.strip() == "apple"
    apple_scam = is_apple & (
        ((df["device_age"] <= 1.5) & (price < 75000))
        | ((df["device_age"] <= 2.5) & (price < 50000))
    )

    # 6. Granular Age Cohorts
    df["age_cohort"] = pd.cut(
        df["device_age"],
        bins=[-np.inf, 1.0, 2.5, 4.5, np.inf],
        labels=["current", "near", "mid", "legacy"],
    )

    # 7. Cohort Medians (Grouped by make + age_cohort)
    cohort_medians = df.groupby(["make", "age_cohort"], observed=True)[
        "price_pkr"
    ].transform("median")

    # Fallback for sparse cohorts (group by make only, then overall market)
    make_medians = df.groupby("make", observed=True)["price_pkr"].transform("median")
    market_median = price.median()
    effective_median = cohort_medians.fillna(make_medians).fillna(market_median)

    # 8. Relative Bounds:
    # - Legitimate used phones rarely dip below 28% of the cohort median (installments drop to 10-20%)
    # - High-end outliers (accidental extra zeros like typing 400,000 instead of 40,000) exceed 3.5x median
    valid_lower = price >= (0.28 * effective_median)
    valid_upper = price <= (3.50 * effective_median)

    # 9. Global Baseline Bounds (rolling 1st and 99.5th percentiles)
    global_floor = max(6000.0, price.quantile(0.01))
    global_ceiling = min(650000.0, price.quantile(0.995))
    valid_global = (price >= global_floor) & (price <= global_ceiling)

    # Combine all validity masks
    valid_mask = (
        valid_lower
        & valid_upper
        & valid_global
        & ~is_placeholder
        & ~impossible_ram_budget
        & ~apple_scam
    )

    # Drop temporary cohorts and return filtered copy
    return df[valid_mask].drop(columns=["age_cohort"]).copy()


def engineer_features(df: pd.DataFrame):
    df = df.copy()

    df["mah_per_inches"] = df["battery_mah"] / df["display_size_inches"]
    df["listing_date"] = pd.to_datetime(df["listing_datetime_utc"], errors="coerce")
    years = pd.to_numeric(df["release_year"], errors="coerce")
    release_dates = pd.to_datetime(
        years.where(years.notna()).astype("Int64").astype(str) + "-07-01",
        format="%Y-%m-%d",
        errors="coerce",
    )
    df["synthetic_release_date"] = release_dates
    df["device_age"] = (
        df["listing_date"] - df["synthetic_release_date"]
    ).dt.days / 365.25

    return df


def process_and_save_pipeline(
    input_path: str | Path, output_path: str | Path
) -> pd.DataFrame:
    """Reads raw dataset from input_path, executes full cleaning and feature

    engineering pipeline sequentially, and saves processed DataFrame to
    output_path.
    """
    input_path = Path(input_path)
    output_path = Path(output_path)

    df_raw = pd.read_csv(input_path)

    # Sequential execution: Simple Clean -> Relative Dynamic Clean -> Feature Engineering
    df_step1 = simple_cleaner(df_raw)
    df_step2 = dynamic_relative_cleaning(df_step1)
    df_final = engineer_features(df_step2)

    output_path.parent.mkdir(parents=True, exist_ok=True)

    df_final.to_csv(output_path, index=False)
    print(
        f"Pipeline complete: {len(df_raw)} raw rows processed -> {len(df_final)} clean rows saved to {output_path}"
    )

    return df_final


if __name__ == "__main__":
    input_file_path = BASE_DIR / "data" / "olx" / "olx_augmented.csv"
    output_file_path = BASE_DIR / "data" / "olx" / "olx_augmented_cleaned.csv"

    df_cleaned = process_and_save_pipeline(
        input_path=input_file_path, output_path=output_file_path
    )
