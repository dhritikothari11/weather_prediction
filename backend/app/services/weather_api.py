"""
Fetches current weather from OpenWeatherMap and normalises it to our schema.
"""
import logging
import requests
from datetime import datetime

from app.configs.settings import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


def fetch_current_weather(city: str = None) -> dict:
    city = city or settings.DEFAULT_CITY

    if settings.OWM_API_KEY == "YOUR_OPENWEATHERMAP_API_KEY":
        logger.warning("No OWM API key set — returning mock data.")
        return _mock_weather(city)

    url = f"{settings.OWM_BASE_URL}/weather"
    params = {"q": city, "appid": settings.OWM_API_KEY, "units": "metric"}

    try:
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        raw = resp.json()
        return _parse_owm(raw, city)
    except requests.RequestException as e:
        logger.error(f"OWM fetch failed: {e}. Returning mock.")
        return _mock_weather(city)


def _parse_owm(raw: dict, city: str) -> dict:
    main     = raw.get("main", {})
    wind     = raw.get("wind", {})
    rain     = raw.get("rain", {})
    clouds   = raw.get("clouds", {})
    weather  = raw.get("weather", [{}])[0]

    return {
        "city":        city,
        "state":       raw.get("sys", {}).get("country", "IN"),
        "temp_max":    main.get("temp_max", main.get("temp", 30)),
        "temp_min":    main.get("temp_min", main.get("temp", 22)),
        "rainfall":    rain.get("1h", 0.0),
        "humidity":    main.get("humidity", 60),
        "wind_speed":  wind.get("speed", 0) * 3.6,  # m/s → km/h
        "pressure":    main.get("pressure", 1010),
        "cloud_cover": clouds.get("all", 20),
        "timestamp":   datetime.utcnow().isoformat(),
        "description": weather.get("description", ""),
        "icon":        weather.get("icon", ""),
    }


def _mock_weather(city: str) -> dict:
    import random, math
    month = datetime.utcnow().month
    is_monsoon = month in [6, 7, 8, 9]
    is_summer  = month in [3, 4, 5]

    base = 32 if is_summer else 26
    rain = round(random.uniform(20, 90), 1) if is_monsoon else round(random.uniform(0, 5), 1)

    return {
        "city":        city,
        "state":       "Maharashtra",
        "temp_max":    round(base + random.uniform(0, 5), 1),
        "temp_min":    round(base - random.uniform(5, 10), 1),
        "rainfall":    rain,
        "humidity":    round(random.uniform(70, 95) if is_monsoon else random.uniform(30, 60), 1),
        "wind_speed":  round(random.uniform(5, 40), 1),
        "pressure":    round(random.uniform(998, 1012), 1),
        "cloud_cover": round(random.uniform(50, 90) if is_monsoon else random.uniform(10, 40), 1),
        "timestamp":   datetime.utcnow().isoformat(),
        "description": "mock data (no API key)",
        "icon":        "10d",
    }
