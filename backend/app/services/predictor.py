"""
Predictor: loads saved model + scaler, runs inference on a WeatherData dict.
"""
import os
import logging
import numpy as np
import joblib
import pandas as pd
from typing import Dict

from app.data_pipeline.pipeline import feature_engineer, FEATURE_COLS, LABEL_INV
from app.configs.settings import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

_model  = None
_scaler = None


def _load():
    global _model, _scaler
    if _model is None:
        mp = os.path.join(settings.MODEL_DIR, "best_model.joblib")
        sp = os.path.join(settings.MODEL_DIR, "scaler.joblib")
        if not os.path.exists(mp):
            raise FileNotFoundError(
                "Model not found. Run: python -m app.training.train"
            )
        _model  = joblib.load(mp)
        _scaler = joblib.load(sp)
        logger.info("Model and scaler loaded.")
    return _model, _scaler


def weather_dict_to_df(data: dict) -> pd.DataFrame:
    """Convert raw API / request dict to a single-row DataFrame."""
    import datetime
    row = {
        "date":        pd.Timestamp(data.get("timestamp") or datetime.datetime.utcnow()),
        "city":        data.get("city", "Unknown"),
        "state":       data.get("state", ""),
        "temp_max":    float(data.get("temp_max", 30)),
        "temp_min":    float(data.get("temp_min", 22)),
        "rainfall":    float(data.get("rainfall", 0)),
        "humidity":    float(data.get("humidity", 60)),
        "wind_speed":  float(data.get("wind_speed", 10)),
        "pressure":    float(data.get("pressure", 1010)),
        "cloud_cover": float(data.get("cloud_cover", 30)),
    }
    return pd.DataFrame([row])


def predict(data: dict) -> Dict:
    model, scaler = _load()

    df = weather_dict_to_df(data)
    df = feature_engineer(df)

    # Ensure all feature cols exist
    for col in FEATURE_COLS:
        if col not in df.columns:
            df[col] = 0.0

    X = df[FEATURE_COLS].fillna(0)
    X_s = scaler.transform(X)

    label_idx  = int(model.predict(X_s)[0])
    prediction = LABEL_INV.get(label_idx, "Normal")

    proba = model.predict_proba(X_s)[0]
    confidence = round(float(proba[label_idx]) * 100, 2)

    row = df.iloc[0]
    risk = compute_risk(
        rainfall=row["rainfall"],
        rainfall_3d=row.get("rainfall_3d_acc", row["rainfall"]),
        temp_max=row["temp_max"],
        wind_speed=row["wind_speed"],
        humidity=row["humidity"],
    )

    return {
        "city":         data.get("city", "Unknown"),
        "prediction":   prediction,
        "confidence":   confidence,
        "flood_risk":   risk["flood_risk"],
        "heatwave_risk":risk["heatwave_risk"],
        "storm_risk":   risk["storm_risk"],
        "features_used": {col: round(float(X.iloc[0][col]), 3) for col in FEATURE_COLS},
    }


def compute_risk(
    rainfall: float,
    rainfall_3d: float,
    temp_max: float,
    wind_speed: float,
    humidity: float,
) -> Dict[str, str]:

    # Flood / Heavy Rainfall risk
    flood_score = (rainfall / 64.5) * 0.5 + (rainfall_3d / 150) * 0.5
    flood_risk = "High" if flood_score > 0.8 else "Moderate" if flood_score > 0.4 else "Low"

    # Heatwave risk
    hw_score = max(0, (temp_max - 35) / 10) * 0.7 + max(0, (humidity - 40) / 60) * 0.3
    heatwave_risk = "High" if hw_score > 0.7 else "Moderate" if hw_score > 0.3 else "Low"

    # Storm risk
    st_score = min(1.0, wind_speed / 90)
    storm_risk = "High" if st_score > 0.7 else "Moderate" if st_score > 0.35 else "Low"

    return {
        "flood_risk":    flood_risk,
        "heatwave_risk": heatwave_risk,
        "storm_risk":    storm_risk,
        "flood_score":   round(flood_score, 3),
        "heatwave_score":round(hw_score, 3),
        "storm_score":   round(st_score, 3),
    }
