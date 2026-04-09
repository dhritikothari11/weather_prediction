# 🌩 WeatherSense AI
### AI-Based Extreme Weather Prediction & Risk Intelligence System

Final-year engineering project — full-stack ML system for predicting extreme weather events in India.

---

## 🏗 Architecture

```
OpenWeatherMap API
       ↓
FastAPI Backend (Python)
  ├── Data Pipeline (pandas + feature engineering)
  ├── ML Models (RandomForest + XGBoost, GridSearchCV)
  ├── Risk Module (Flood / Heatwave / Storm)
  ├── Alert Engine
  └── SQLite Database
       ↓
React Dashboard (Recharts)
  ├── Current Weather Stats
  ├── ML Prediction + Confidence
  ├── Risk Radar Chart
  ├── Alert Panel
  ├── Temperature / Rainfall / Humidity history charts
  └── Model Evaluation Metrics
```

---

## 📊 Dataset

**Source:** [Indian Rainfall and Weather Data — Kaggle](https://www.kaggle.com/datasets/ameydilipmorye/indian-rainfall-and-weather-data)

**Schema:**

| Column | Type | Description |
|---|---|---|
| date | datetime | Daily date |
| city | string | Indian city |
| state | string | Indian state |
| temp_max | float | Max temperature °C |
| temp_min | float | Min temperature °C |
| rainfall | float | Rainfall mm |
| humidity | float | Relative humidity % |
| wind_speed | float | Wind speed km/h |
| pressure | float | Pressure hPa |
| cloud_cover | float | Cloud cover % |
| extreme_event | string | Label |

**Labels:** `Normal` · `Heavy Rainfall` · `Heatwave` · `Storm Risk` · `High Wind Event`

---

## 🚀 Quick Start

### Option A — Local (Recommended for development)

```bash
# 1. Clone / unzip project
cd weather-system

# 2. Backend
cd backend
pip install -r requirements.txt

# 3. Add your dataset
cp /path/to/your/weather_data.csv data/weather_data.csv
# OR generate mock data:
python generate_mock_data.py

# 4. Train models
python -m app.training.train

# 5. Start API
uvicorn app.main:app --reload --port 8000
# → API docs at http://localhost:8000/docs

# 6. Frontend (new terminal)
cd ../frontend
npm install
npm start
# → Dashboard at http://localhost:3000
```

### Option B — Docker Compose

```bash
# Add your OWM API key to backend/.env first
cd weather-system
docker-compose up --build
# → Dashboard at http://localhost:3000
# → API at http://localhost:8000
```

---

## 🔑 API Key Setup

1. Sign up at https://openweathermap.org/api (free tier is enough)
2. Edit `backend/.env`:
   ```
   OWM_API_KEY=your_actual_key_here
   ```
3. Without a key, the system runs on **mock data** automatically — useful for demos.

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/weather/current?city=Mumbai` | Live weather |
| GET | `/api/weather/predict?city=Mumbai` | ML prediction |
| GET | `/api/risk-analysis?city=Mumbai` | Risk scores |
| GET | `/api/alerts?city=Mumbai` | Active alerts |
| GET | `/api/history?limit=48` | DB weather history |
| GET | `/api/model-metrics` | Training metrics |
| GET | `/docs` | Swagger UI |

---

## 🧠 ML Pipeline

### Features (21 total)
- Raw: `temp_max`, `temp_min`, `rainfall`, `humidity`, `wind_speed`, `pressure`, `cloud_cover`
- Engineered: `temp_range`, `temp_mean`, `temp_anomaly`, `humidity_index`, `wind_intensity`
- Rolling: `rainfall_3d_acc`, `rainfall_7d_acc`, `temp_max_3d_avg`
- Seasonal: `month_sin`, `month_cos`, `is_monsoon`, `season`
- Physical: `heat_index`, `pressure_diff`

### Models
| Model | Tuning | CV |
|---|---|---|
| RandomForestClassifier | GridSearchCV | 3-fold Stratified |
| XGBClassifier | GridSearchCV | 3-fold Stratified |

Best model selected by **weighted F1 score** and saved to `models/best_model.joblib`.

---

## 🚨 Alert Thresholds (IMD Standards)

| Event | Threshold |
|---|---|
| Heavy Rainfall | > 64.5 mm |
| Extreme Rainfall | > 129 mm |
| Heatwave | > 40°C |
| Severe Heatwave | > 45°C |
| High Wind | > 62 km/h (Beaufort 8) |
| Severe Storm | > 93 km/h |

---

## 📁 Folder Structure

```
weather-system/
├── docker-compose.yml
├── backend/
│   ├── app/
│   │   ├── main.py                    # FastAPI app entry
│   │   ├── api/routes.py              # All endpoints
│   │   ├── configs/settings.py        # Pydantic settings
│   │   ├── data_pipeline/pipeline.py  # ETL + feature engineering
│   │   ├── models/
│   │   │   ├── database.py            # SQLAlchemy ORM
│   │   │   └── schemas.py             # Pydantic schemas
│   │   ├── services/
│   │   │   ├── predictor.py           # Model inference
│   │   │   ├── weather_api.py         # OWM integration
│   │   │   └── alert_service.py       # Alert generation
│   │   ├── training/train.py          # ML training script
│   │   └── utils/
│   │       ├── logger.py
│   │       └── helpers.py
│   ├── data/weather_data.csv          # ← Put your CSV here
│   ├── models/                        # Auto-created after training
│   ├── database/                      # SQLite auto-created
│   ├── generate_mock_data.py
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env
└── frontend/
    ├── public/index.html
    ├── src/
    │   ├── App.js                     # Root component
    │   ├── App.css                    # Full dark theme
    │   ├── index.js
    │   ├── components/
    │   │   ├── Header.js
    │   │   ├── WeatherStats.js
    │   │   ├── PredictionCard.js
    │   │   ├── RiskRadar.js
    │   │   ├── AlertPanel.js
    │   │   ├── TemperatureChart.js
    │   │   ├── RainfallChart.js
    │   │   ├── HumidityWindChart.js
    │   │   ├── ModelMetrics.js
    │   │   ├── FeatureImportance.js
    │   │   └── ErrorBanner.js
    │   ├── hooks/useWeatherData.js    # Data fetching hook
    │   └── utils/
    │       ├── api.js                 # API calls
    │       └── formatters.js          # Helpers
    ├── Dockerfile
    ├── nginx.conf
    └── package.json
```

---

## 📝 Notes

- The system **auto-refreshes** every 60 seconds
- Works **without an OWM API key** using realistic mock data
- SQLite stores all weather records and prediction logs for history charts
- Drop your real Kaggle CSV at `backend/data/weather_data.csv` and re-run training
