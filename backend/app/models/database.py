from sqlalchemy import create_engine, Column, Integer, Float, String, DateTime, Text
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime
import os

# Resolve database dir relative to this file, not the working directory
_HERE     = os.path.dirname(os.path.abspath(__file__))          # .../app/models
_DB_DIR   = os.path.abspath(os.path.join(_HERE, "..", "..", "database"))
_DB_FILE  = os.path.join(_DB_DIR, "weather.db")

os.makedirs(_DB_DIR, exist_ok=True)

DATABASE_URL = f"sqlite:///{_DB_FILE}"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class WeatherRecord(Base):
    __tablename__ = "weather_records"
    id          = Column(Integer, primary_key=True, index=True)
    timestamp   = Column(DateTime, default=datetime.utcnow)
    city        = Column(String(100))
    state       = Column(String(100))
    temp_max    = Column(Float)
    temp_min    = Column(Float)
    rainfall    = Column(Float)
    humidity    = Column(Float)
    wind_speed  = Column(Float)
    pressure    = Column(Float)
    cloud_cover = Column(Float)
    source      = Column(String(50), default="api")   # 'api' or 'csv'


class PredictionLog(Base):
    __tablename__ = "prediction_logs"
    id              = Column(Integer, primary_key=True, index=True)
    timestamp       = Column(DateTime, default=datetime.utcnow)
    city            = Column(String(100))
    prediction      = Column(String(100))
    confidence      = Column(Float)
    flood_risk      = Column(String(20))
    heatwave_risk   = Column(String(20))
    storm_risk      = Column(String(20))
    raw_features    = Column(Text)


class Alert(Base):
    __tablename__ = "alerts"
    id          = Column(Integer, primary_key=True, index=True)
    timestamp   = Column(DateTime, default=datetime.utcnow)
    city        = Column(String(100))
    alert_type  = Column(String(100))
    severity    = Column(String(20))
    message     = Column(Text)
    is_active   = Column(Integer, default=1)


def init_db():
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
