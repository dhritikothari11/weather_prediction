import json
import logging
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session

from app.models.database import get_db, WeatherRecord, PredictionLog, Alert
from app.models.schemas import WeatherData, PredictionResult, AlertOut, RiskAnalysis
from app.services.weather_api import fetch_current_weather
from app.services.predictor import predict, compute_risk
from app.services.alert_service import generate_alerts
from app.configs.settings import get_settings

logger = logging.getLogger(__name__)
router = APIRouter()
settings = get_settings()


# ── GET /weather/current ─────────────────────────────────────────────────────
@router.get("/weather/current", summary="Fetch current weather for a city")
def get_current_weather(
    city: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    city = city or settings.DEFAULT_CITY
    data = fetch_current_weather(city)

    # Persist to DB
    try:
        record = WeatherRecord(
            city=data["city"], state=data.get("state", ""),
            temp_max=data["temp_max"], temp_min=data["temp_min"],
            rainfall=data["rainfall"], humidity=data["humidity"],
            wind_speed=data["wind_speed"], pressure=data["pressure"],
            cloud_cover=data["cloud_cover"], source="api",
        )
        db.add(record)
        db.commit()
    except Exception as e:
        logger.warning(f"DB write failed: {e}")

    return {"status": "ok", "data": data}


# ── GET /weather/predict ─────────────────────────────────────────────────────
@router.get("/weather/predict", summary="Predict extreme weather event")
def get_prediction(
    city: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    city = city or settings.DEFAULT_CITY
    weather = fetch_current_weather(city)

    try:
        result = predict(weather)
    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail=str(e))

    # Persist prediction log
    try:
        log = PredictionLog(
            city=city,
            prediction=result["prediction"],
            confidence=result["confidence"],
            flood_risk=result["flood_risk"],
            heatwave_risk=result["heatwave_risk"],
            storm_risk=result["storm_risk"],
            raw_features=json.dumps(result["features_used"]),
        )
        db.add(log)
        db.commit()
    except Exception as e:
        logger.warning(f"DB write failed: {e}")

    return {"status": "ok", "data": result}


# ── GET /risk-analysis ───────────────────────────────────────────────────────
@router.get("/risk-analysis", summary="Detailed risk analysis for a city")
def get_risk_analysis(
    city: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    city = city or settings.DEFAULT_CITY
    weather = fetch_current_weather(city)

    risk = compute_risk(
        rainfall=weather["rainfall"],
        rainfall_3d=weather["rainfall"] * 1.8,   # estimate 3-day accumulation
        temp_max=weather["temp_max"],
        wind_speed=weather["wind_speed"],
        humidity=weather["humidity"],
    )

    risks = ["Low", "Moderate", "High"]
    order = {r: i for i, r in enumerate(risks)}
    overall_score = max(
        order[risk["flood_risk"]],
        order[risk["heatwave_risk"]],
        order[risk["storm_risk"]],
    )
    overall = risks[overall_score]

    return {
        "status": "ok",
        "data": {
            "city": city,
            "flood_risk":     risk["flood_risk"],
            "flood_score":    risk["flood_score"],
            "heatwave_risk":  risk["heatwave_risk"],
            "heatwave_score": risk["heatwave_score"],
            "storm_risk":     risk["storm_risk"],
            "storm_score":    risk["storm_score"],
            "overall_risk":   overall,
        }
    }


# ── GET /alerts ──────────────────────────────────────────────────────────────
@router.get("/alerts", summary="Get active weather alerts")
def get_alerts(
    city: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    city = city or settings.DEFAULT_CITY
    weather = fetch_current_weather(city)

    try:
        pred_result = predict(weather)
        prediction  = pred_result["prediction"]
        risk        = {
            "flood_risk":    pred_result["flood_risk"],
            "heatwave_risk": pred_result["heatwave_risk"],
            "storm_risk":    pred_result["storm_risk"],
        }
    except FileNotFoundError:
        prediction = "Normal"
        risk = {"flood_risk": "Low", "heatwave_risk": "Low", "storm_risk": "Low"}

    alerts = generate_alerts(weather, prediction, risk)

    # Persist alerts
    try:
        for a in alerts:
            db_alert = Alert(
                city=a["city"], alert_type=a["alert_type"],
                severity=a["severity"], message=a["message"],
                timestamp=a["timestamp"],
            )
            db.add(db_alert)
        db.commit()
    except Exception as e:
        logger.warning(f"Alert DB write failed: {e}")

    return {"status": "ok", "city": city, "alerts": alerts}


# ── GET /history ─────────────────────────────────────────────────────────────
@router.get("/history", summary="Recent weather records from DB")
def get_history(limit: int = Query(default=48), db: Session = Depends(get_db)):
    records = (
        db.query(WeatherRecord)
        .order_by(WeatherRecord.timestamp.desc())
        .limit(limit)
        .all()
    )
    out = []
    for r in records:
        out.append({
            "id": r.id, "city": r.city, "state": r.state,
            "temp_max": r.temp_max, "temp_min": r.temp_min,
            "rainfall": r.rainfall, "humidity": r.humidity,
            "wind_speed": r.wind_speed, "pressure": r.pressure,
            "cloud_cover": r.cloud_cover,
            "timestamp": r.timestamp.isoformat() if r.timestamp else "",
        })
    return {"status": "ok", "data": out}


# ── GET /model-metrics ───────────────────────────────────────────────────────
@router.get("/model-metrics", summary="ML model evaluation metrics")
def get_model_metrics():
    import os
    path = os.path.join(settings.MODEL_DIR, "metrics.json")
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Model not trained yet. Run training script.")
    with open(path) as f:
        metrics = json.load(f)
    return {"status": "ok", "data": metrics}
