"""
Alert generation based on thresholds and risk levels.
"""
from datetime import datetime
from typing import List, Dict
from app.configs.settings import get_settings

settings = get_settings()

SEVERITY_ORDER = {"Low": 0, "Moderate": 1, "High": 2}


def generate_alerts(weather: dict, prediction: str, risk: dict) -> List[Dict]:
    alerts = []
    city = weather.get("city", "Unknown")
    now  = datetime.utcnow()

    rainfall    = weather.get("rainfall", 0)
    temp_max    = weather.get("temp_max", 30)
    wind_speed  = weather.get("wind_speed", 0)
    humidity    = weather.get("humidity", 50)

    # ── Rainfall alerts ───────────────────────────────────────────────────
    if rainfall > settings.RAINFALL_HEAVY_MM * 2:
        alerts.append({
            "city": city, "alert_type": "Extreme Rainfall",
            "severity": "High",
            "message": (
                f"Extremely heavy rainfall of {rainfall:.1f} mm recorded in {city}. "
                "Severe flooding possible. Avoid low-lying areas."
            ),
            "timestamp": now,
        })
    elif rainfall > settings.RAINFALL_HEAVY_MM:
        alerts.append({
            "city": city, "alert_type": "Heavy Rainfall Warning",
            "severity": "Moderate",
            "message": (
                f"Heavy rainfall ({rainfall:.1f} mm) in {city}. "
                "Waterlogging and traffic disruption expected."
            ),
            "timestamp": now,
        })

    # ── Temperature alerts ────────────────────────────────────────────────
    if temp_max >= settings.TEMP_HEATWAVE_C + 5:
        alerts.append({
            "city": city, "alert_type": "Severe Heatwave",
            "severity": "High",
            "message": (
                f"Severe heatwave — temperature {temp_max}°C in {city}. "
                "Stay indoors, drink water, avoid direct sunlight."
            ),
            "timestamp": now,
        })
    elif temp_max >= settings.TEMP_HEATWAVE_C:
        alerts.append({
            "city": city, "alert_type": "Heatwave Advisory",
            "severity": "Moderate",
            "message": (
                f"Heatwave conditions: {temp_max}°C in {city}. "
                "Heat exhaustion risk — stay hydrated."
            ),
            "timestamp": now,
        })

    # ── Wind alerts ───────────────────────────────────────────────────────
    if wind_speed > settings.WIND_STORM_KMH * 1.5:
        alerts.append({
            "city": city, "alert_type": "Severe Storm Warning",
            "severity": "High",
            "message": (
                f"Severe storm: wind speed {wind_speed:.1f} km/h in {city}. "
                "Structural damage possible. Stay indoors."
            ),
            "timestamp": now,
        })
    elif wind_speed > settings.WIND_STORM_KMH:
        alerts.append({
            "city": city, "alert_type": "High Wind Warning",
            "severity": "Moderate",
            "message": (
                f"High winds ({wind_speed:.1f} km/h) in {city}. "
                "Secure loose objects. Avoid outdoor activities."
            ),
            "timestamp": now,
        })

    # ── Prediction-based alerts ───────────────────────────────────────────
    if prediction == "Storm Risk" and not any(a["alert_type"] == "Severe Storm Warning" for a in alerts):
        alerts.append({
            "city": city, "alert_type": "Storm Risk (ML Predicted)",
            "severity": "Moderate",
            "message": f"ML model predicts Storm Risk for {city}. Monitor conditions closely.",
            "timestamp": now,
        })

    if prediction == "Heavy Rainfall" and not alerts:
        alerts.append({
            "city": city, "alert_type": "Heavy Rainfall (ML Predicted)",
            "severity": "Moderate",
            "message": f"ML model predicts Heavy Rainfall in {city}. Carry rain gear.",
            "timestamp": now,
        })

    # ── Flood risk from risk module ───────────────────────────────────────
    if risk.get("flood_risk") == "High" and not any(a["alert_type"].startswith("Extreme") for a in alerts):
        alerts.append({
            "city": city, "alert_type": "Flood Risk Alert",
            "severity": "High",
            "message": (
                f"High flood risk detected in {city}. "
                "Cumulative rainfall exceeds safe thresholds."
            ),
            "timestamp": now,
        })

    # Default: all clear
    if not alerts:
        alerts.append({
            "city": city, "alert_type": "All Clear",
            "severity": "Low",
            "message": f"No extreme weather alerts for {city}. Conditions are normal.",
            "timestamp": now,
        })

    # Sort by severity
    alerts.sort(key=lambda a: SEVERITY_ORDER.get(a["severity"], 0), reverse=True)
    return alerts
