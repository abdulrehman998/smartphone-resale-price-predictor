from datetime import UTC, datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from category_encoders import CountEncoder
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    mean_absolute_error,
    mean_absolute_percentage_error,
    mean_squared_error,
    r2_score,
    root_mean_squared_error,
)
from sklearn.model_selection import KFold, cross_val_predict
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler, TargetEncoder

BASE_DIR = Path(__file__).resolve().parents[2]
model_path = BASE_DIR / "models" / "latest_model.joblib"
data_path = BASE_DIR / "data" / "olx" / "olx_augmented_cleaned.csv"
metrics_path = BASE_DIR / "models" / "model_performance_history.csv"


def log_price(price):
    return np.log1p(price)


def inverse_log_price(price):
    return np.expm1(price)


num_cols = [
    "display_height_px",
    "storage_gb",
    "ram_capacity",
    "release_year",
    "display_width_px",
    "main_camera_mp",
    "display_size_inches",
    "battery_mah",
    "mah_per_inches",
]
bin_cols = ["is_jv", "hardware_repaired", "pta_approved"]
geo_cols = ["logitude", "latitude"]
cat_one_hot_cols = ["os_family", "condition", "make"]
cat_target_cols = ["city", "chipset"]
cat_cols = ["os_family", "condition", "make", "city", "chipset"]


kf = KFold(n_splits=5, random_state=42, shuffle=True)
standard_scaler = StandardScaler()
one_hot_encoder = OneHotEncoder(handle_unknown="ignore")
target_encoder = TargetEncoder(cv=kf)  # type: ignore
count_encoder = CountEncoder()

num_pipeline = make_pipeline(SimpleImputer(strategy="median"), standard_scaler)
bin_pipeline = make_pipeline(SimpleImputer(strategy="most_frequent"))

cat_pipelime = make_pipeline(SimpleImputer(strategy="most_frequent"), one_hot_encoder)
target_cat_pipeline = make_pipeline(
    SimpleImputer(
        strategy="most_frequent",
    ),
    target_encoder,
)

cat_boost_pipelime = make_pipeline(SimpleImputer(strategy="most_frequent"))

cat_boost_preprocessing_pipeline = ColumnTransformer(
    [
        ("numPipeline", num_pipeline, num_cols),
        ("binPipeline", bin_pipeline, bin_cols),
        ("catBoostPipeline", cat_boost_pipelime, cat_cols),
    ]
)


preprocessing_pipeline = ColumnTransformer(
    [
        ("numPipeline", num_pipeline, num_cols),
        ("binPipeline", bin_pipeline, bin_cols),
        ("catOneHotPipeline", cat_pipelime, cat_one_hot_cols),
        ("catTargetPipeline", target_cat_pipeline, cat_target_cols),
    ]
)

rfr = RandomForestRegressor(
    random_state=42,
    max_depth=16,
    max_features=0.6,
    min_samples_leaf=2,
    min_samples_split=5,
    n_estimators=500,
)

final_pipeline = Pipeline([("preprocessing", preprocessing_pipeline), ("rfr", rfr)])
kf_cv = KFold(n_splits=5, random_state=42, shuffle=True)


def save_performance_record(metrics: dict, csv_path: Path = metrics_path):
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    record_df = pd.DataFrame([metrics])
    file_exists = csv_path.exists()
    record_df.to_csv(csv_path, mode="a", index=False, header=not file_exists)


def train_and_save_model():
    df = pd.read_csv(data_path)

    X = df.drop(columns=["price_pkr"])
    Y = df["price_pkr"]

    y_log = log_price(Y)
    pred_log = cross_val_predict(final_pipeline, X, y_log, cv=kf_cv)

    pred = inverse_log_price(pred_log)

    mse = mean_squared_error(Y, pred)
    rmse = root_mean_squared_error(Y, pred)
    r2 = r2_score(Y, pred)
    r2_log = r2_score(y_log, pred_log)
    mae = mean_absolute_error(Y, pred)
    mape = mean_absolute_percentage_error(Y, pred)

    print("Latest model performance:")
    print(f"MAE: {mae}")
    print(f"MAPE: {mape}")
    print(f"MSE: {mse}")
    print(f"RMSE: {rmse}")
    print(f"R2: {r2}")
    print(f"R2 Log: {r2_log}")

    final_pipeline.fit(X, y_log)

    model_path.parent.mkdir(parents=True, exist_ok=True)

    joblib.dump(final_pipeline, model_path)
    print(f"Latest model saved to {model_path}")

    performance_record = {
        "saved_at_utc": datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S"),
        "saved_date": datetime.now(UTC).strftime("%Y-%m-%d"),
        "n_samples": len(df),
        "mae": mae,
        "mape": mape,
        "mse": mse,
        "rmse": rmse,
        "r2": r2,
        "r2_log": r2_log,
    }
    save_performance_record(performance_record, metrics_path)
    print(f"Model performance appended to {metrics_path}")


if __name__ == "__main__":
    train_and_save_model()
