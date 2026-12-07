from contextlib import asynccontextmanager
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .schemas import PredictionInput

BASE_DIR = Path(__file__).resolve().parents[2]
MODEL_PATH = BASE_DIR / "models" / "latest_model.joblib"
SATISFACTION_CSV_PATH = BASE_DIR / "data" / "feedback" / "user_satisfaction.csv"
PERFORMANCE_CSV_PATH = BASE_DIR / "models" / "model_performance_history.csv"

model_pipeline = None


class SatisfactionInput(BaseModel):
    user_id: str
    satisfied: bool
    timestamp: str | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global model_pipeline
    try:
        model_pipeline = joblib.load(MODEL_PATH)
        print("Model artifact loaded successfully.")
    except Exception as e:
        print(f"Failed to load model artifact: {e}")

    yield
    model_pipeline = None
    print("App shutting down")


app = FastAPI(
    title="Smartphone Price Predictor API",
    description="Inference API serving log-transformed Random Forest predictions in raw PKR",
    version="1.0",
    lifespan=lifespan,
    telemetry={"tracing": False, "logs": False},
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict to your domain in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def inverse_log_price(price):
    return np.expm1(price)


@app.get("/health")
def health_check():
    return {"status": "ok", "model_loaded": model_pipeline is not None}


@app.post("/predict")
def make_prediction(data: PredictionInput):
    if model_pipeline is None:
        raise HTTPException(
            status_code=500, detail="Something went wrong, please try again later"
        )
    try:
        input_df = pd.DataFrame([data.model_dump()])
        pred_log = model_pipeline.predict(input_df)[0]
        pred_price = float(inverse_log_price(pred_log))

        price_7_percent = float((pred_price * 7) / 100)
        upper_bound = pred_price + price_7_percent
        lower_bound = pred_price - price_7_percent

        return {
            "asking_price": float(np.round(pred_price, -2)),
            "bargaining_range": {
                "min": float(np.round(lower_bound, -2)),
                "max": float(np.round(upper_bound, -2)),
            },
            "currency": "PKR",
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error occurred: {e}")


@app.get("/admin/model-performance")
def get_model_performance():
    try:
        if not PERFORMANCE_CSV_PATH.exists():
            return {"metrics": []}

        df = pd.read_csv(PERFORMANCE_CSV_PATH)
        if df.empty:
            return {"metrics": []}

        if "saved_at_utc" in df.columns:
            df = df.sort_values("saved_at_utc")
        elif "saved_date" in df.columns:
            df = df.sort_values("saved_date")

        return {"metrics": df.where(pd.notna(df), None).to_dict(orient="records")}
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error loading model performance metrics: {e}"
        )
