from pydantic_settings import BaseSettings
from functools import lru_cache
import os

_HERE        = os.path.dirname(os.path.abspath(__file__))   # .../backend/app/configs
_BACKEND_DIR = os.path.abspath(os.path.join(_HERE, "..", ".."))  # .../backend

def _p(*parts) -> str:
    return os.path.join(_BACKEND_DIR, *parts)


class Settings(BaseSettings):
    APP_NAME: str = "AI Extreme Weather Prediction System"
    VERSION: str  = "1.0.0"
    DEBUG: bool   = True

    # OpenWeatherMap – replace with your key
    OWM_API_KEY: str  = "YOUR_OPENWEATHERMAP_API_KEY"
    OWM_BASE_URL: str = "https://api.openweathermap.org/data/2.5"
    DEFAULT_CITY: str = "Mumbai"

    # Database
    DATABASE_URL: str = f"sqlite:///{_p('database', 'weather.db')}"

    # ✅ Drop your Kaggle CSV into backend/database/ named weather_data.csv
    DATA_PATH: str = _p("database", "weather_data.csv")
    MODEL_DIR: str = _p("models")

    # Thresholds (IMD standards)
    RAINFALL_HEAVY_MM: float = 64.5
    TEMP_HEATWAVE_C: float   = 40.0
    WIND_STORM_KMH: float    = 62.0
    HUMIDITY_HIGH: float     = 85.0

    class Config:
        env_file = _p(".env")
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
