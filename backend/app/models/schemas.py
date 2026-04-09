from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class WeatherData(BaseModel):
    city: str
    state: Optional[str] = ""
    temp_max: float
    temp_min: float
    rainfall: float
    humidity: float
    wind_speed: float
    pressure: float
    cloud_cover: float
    timestamp: Optional[datetime] = None


class PredictionResult(BaseModel):
    city: str
    prediction: str
    confidence: float
    flood_risk: str
    heatwave_risk: str
    storm_risk: str
    features_used: dict


class AlertOut(BaseModel):
    id: int
    city: str
    alert_type: str
    severity: str
    message: str
    timestamp: datetime
    is_active: int

    class Config:
        from_attributes = True


class RiskAnalysis(BaseModel):
    city: str
    flood_risk: str
    flood_score: float
    heatwave_risk: str
    heatwave_score: float
    storm_risk: str
    storm_score: float
    overall_risk: str
