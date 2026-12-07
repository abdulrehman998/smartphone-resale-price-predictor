import json
from pathlib import Path

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_PATH = "data/olx/olx_augmented.csv"
OUTPUT_JSON = "models/feature_options.json"


DROPDOWN_FEATURES = [
    "storage_gb",
    "ram_capacity",
    "release_year",
    "main_camera_mp",
    "display_size_inches",
    "os_family",
    "condition",
    "make",
    "city",
    "chipset",
]


def to_python_scalar(val):
    if isinstance(val, (np.integer,)):
        return int(val)
    if isinstance(val, (np.floating,)):
        return float(val)
    if isinstance(val, (np.bool_,)):
        return bool(val)
    return val


def extract_feature_values(df: pd.DataFrame) -> dict:
    options = {}
    feature_cols = [col for col in DROPDOWN_FEATURES if col in df.columns]

    for col in feature_cols:
        series = df[col].dropna()
        uniques = [to_python_scalar(v) for v in series.unique()]

        # Sort when values are mutually comparable (all numbers or all strings)
        if all(isinstance(v, (int, float)) for v in uniques) or all(
            isinstance(v, str) for v in uniques
        ):
            uniques = sorted(uniques)

        options[col] = {
            "dtype": str(df[col].dtype),
            "unique_count": len(uniques),
            "values": uniques,
        }

    return options


if __name__ == "__main__":
    df = pd.read_csv(DATA_PATH)
    feature_options = extract_feature_values(df)

    Path(OUTPUT_JSON).parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(feature_options, f, indent=2)

    for col, info in feature_options.items():
        preview = info["values"][:10]
        suffix = "..." if len(info["values"]) > 10 else ""
        print(f"{col} ({info['unique_count']}): {preview}{suffix}")

    print(f"\nSaved feature options to {OUTPUT_JSON}")
