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

model_path = "../../model/latest_model.joblib"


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
one_hot_encoder = OneHotEncoder()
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


def train_and_save_model():
    try:
        df = pd.read_csv("../../data/olx/olx_augmented.csv")

        X = df.drop(columns=["price_pkr"])
        Y = df["price_pkr"]

        y_log = log_price(Y)
        pred_log = cross_val_predict(final_pipeline, X, Y, cv=kf_cv)

        pred = inverse_log_price(pred_log)

        mse = mean_squared_error(Y, pred)
        rmse = root_mean_squared_error(Y, pred)
        r2 = r2_score(Y, pred)
        r2_log = r2_score(Y, pred_log)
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
        joblib.dump(final_pipeline, model_path)
        print(f"Latest model saved to {model_path}")
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    train_and_save_model()
