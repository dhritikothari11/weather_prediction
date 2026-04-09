"""
Data pipeline: load Kaggle CSV from database/ → clean → feature engineer → training-ready DataFrame.
Expected CSV location:  backend/database/weather_data.csv
"""
import pandas as pd
import numpy as np
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

COL_ALIASES = {
    "date": "date", "Date": "date", "DATE": "date",
    "time": "date", "Time": "date", "datetime": "date",
    "date_of_record": "date", "Date_of_record": "date", "DATE_OF_RECORD": "date",

    "city": "city", "City": "city", "CITY": "city",
    "station": "city", "Station": "city", "location": "city",
    "station_name": "city", "Station_Name": "city",

    "state": "state", "State": "state", "STATE": "state",
    "region": "state", "Region": "state",
    "district": "state", "District": "state",

    "temp_max": "temp_max", "Temp_Max": "temp_max", "TEMP_MAX": "temp_max",
    "tmax": "temp_max", "Tmax": "temp_max", "max_temp": "temp_max",
    "temperature_max": "temp_max", "MaxTemp": "temp_max", "maxtemp": "temp_max",

    "temp_min": "temp_min", "Temp_Min": "temp_min", "TEMP_MIN": "temp_min",
    "tmin": "temp_min", "Tmin": "temp_min", "min_temp": "temp_min",
    "temperature_min": "temp_min", "MinTemp": "temp_min", "mintemp": "temp_min",

    "temp": "temp_mean_raw", "Temp": "temp_mean_raw",
    "temperature": "temp_mean_raw", "Temperature": "temp_mean_raw",
    "temp_mean": "temp_mean_raw", "mean_temp": "temp_mean_raw",
    "tavg": "temp_mean_raw", "MeanTemp": "temp_mean_raw",
    "avg_temp": "temp_mean_raw", "Avg_Temp": "temp_mean_raw",

    "rainfall": "rainfall", "Rainfall": "rainfall", "RAINFALL": "rainfall",
    "rain": "rainfall", "Rain": "rainfall",
    "precipitation": "rainfall", "Precipitation": "rainfall",
    "precip": "rainfall", "rainfall_mm": "rainfall", "rain_mm": "rainfall",

    "humidity": "humidity", "Humidity": "humidity", "HUMIDITY": "humidity",
    "rh": "humidity", "RH": "humidity",
    "relative_humidity": "humidity", "RelativeHumidity": "humidity",

    "wind_speed": "wind_speed", "Wind_Speed": "wind_speed", "WIND_SPEED": "wind_speed",
    "windspeed": "wind_speed", "WindSpeed": "wind_speed",
    "wind": "wind_speed", "Wind": "wind_speed",
    "wind_kmh": "wind_speed", "wind_kph": "wind_speed",

    "pressure": "pressure", "Pressure": "pressure", "PRESSURE": "pressure",
    "sea_level_pressure": "pressure", "slp": "pressure", "SLP": "pressure",
    "pressure_hpa": "pressure", "mslp": "pressure",
    "air_pressure": "pressure", "Air_Pressure": "pressure", "Air_pressure": "pressure",

    "cloud_cover": "cloud_cover", "Cloud_Cover": "cloud_cover",
    "cloud": "cloud_cover", "Cloud": "cloud_cover",
    "cloudcover": "cloud_cover", "CloudCover": "cloud_cover",
    "cloud_pct": "cloud_cover", "clouds": "cloud_cover",

    "extreme_event": "extreme_event", "Extreme_Event": "extreme_event",
    "event": "extreme_event", "Event": "extreme_event",
    "weather_event": "extreme_event", "label": "extreme_event",
    "Label": "extreme_event", "category": "extreme_event",
}

# ── Labels: 4 consecutive classes (0-3) required by XGBoost ──────────────────
# Storm Risk removed — not detectable from this dataset (no humidity column)
# High Wind Event remapped 4→3 for XGBoost consecutive int requirement
LABEL_MAP = {
    "Normal":          0,
    "Heavy Rainfall":  1,
    "Heatwave":        2,
    "High Wind Event": 3,
    "Storm Risk":      3,   # merged with High Wind Event
}
LABEL_INV = {
    0: "Normal",
    1: "Heavy Rainfall",
    2: "Heatwave",
    3: "High Wind Event",
}

# ── Features: NO raw threshold columns (rainfall, temp_max, wind_speed) ──────
# Those columns are used to GENERATE labels so including them = 100% leakage.
# Only engineered/derived features are used.
FEATURE_COLS = [
    "temp_range",       # temp_max - temp_min
    "temp_mean",        # (temp_max + temp_min) / 2
    "temp_anomaly",     # deviation from monthly mean
    "heat_index",       # Steadman formula
    "humidity",         # default 65 for this dataset (no humidity col)
    "humidity_index",   # humidity * temp_mean / 100
    "pressure",         # air_pressure
    "pressure_diff",    # day-over-day pressure change
    "cloud_cover",      # default 30 for this dataset
    "month_sin",        # circular month encoding
    "month_cos",
    "is_monsoon",       # 1 if June-September else 0
]


def load_csv(path: str) -> pd.DataFrame:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(
            f"\n\n❌  CSV not found at: {path}\n"
            f"    → Copy your Kaggle CSV into backend/database/\n"
            f"    → Rename it to: weather_data.csv\n"
        )
    encodings = ["utf-8", "latin-1", "cp1252", "iso-8859-1", "utf-8-sig"]
    last_err = None
    for enc in encodings:
        try:
            df = pd.read_csv(p, low_memory=False, encoding=enc)
            logger.info(f"Loaded {len(df):,} rows, {len(df.columns)} columns from {p.name}  (encoding={enc})")
            logger.info(f"Original columns: {list(df.columns)}")
            return df
        except (UnicodeDecodeError, ValueError) as e:
            last_err = e
            continue
    raise ValueError(f"Could not read {p.name}. Last error: {last_err}")


def normalise_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    rename = {}
    for col in df.columns:
        if col in COL_ALIASES:
            rename[col] = COL_ALIASES[col]
        else:
            key = col.strip().lower().replace(" ", "_")
            if key in COL_ALIASES:
                rename[col] = COL_ALIASES[key]
    df.rename(columns=rename, inplace=True)

    # If only avg_temp available, synthesise max/min
    if "temp_mean_raw" in df.columns:
        if "temp_max" not in df.columns:
            df["temp_max"] = df["temp_mean_raw"] + 4
        if "temp_min" not in df.columns:
            df["temp_min"] = df["temp_mean_raw"] - 4

    logger.info(f"Normalised columns: {list(df.columns)}")
    return df


def clean(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    numeric = ["temp_max", "temp_min", "rainfall", "humidity",
               "wind_speed", "pressure", "cloud_cover"]

    present = [c for c in numeric if c in df.columns]
    missing = [c for c in numeric if c not in df.columns]

    if missing:
        logger.warning(f"Columns not found (will use defaults): {missing}")
        defaults = {
            "temp_max": 32.0, "temp_min": 24.0, "rainfall": 0.0,
            "humidity": 65.0, "wind_speed": 10.0,
            "pressure": 1013.0, "cloud_cover": 30.0,
        }
        for c in missing:
            df[c] = defaults[c]

    df[numeric] = df[numeric].apply(pd.to_numeric, errors="coerce")
    df.dropna(subset=present, how="all", inplace=True)
    for col in numeric:
        df[col] = df[col].fillna(df[col].median())

    df["temp_max"]    = df["temp_max"].clip(-10, 60)
    df["temp_min"]    = df["temp_min"].clip(-20, 55)
    df["rainfall"]    = df["rainfall"].clip(0, 1000)
    df["humidity"]    = df["humidity"].clip(0, 100)
    df["wind_speed"]  = df["wind_speed"].clip(0, 250)
    df["pressure"]    = df["pressure"].clip(870, 1084)
    df["cloud_cover"] = df["cloud_cover"].clip(0, 100)

    # Parse date
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"], infer_datetime_format=True, errors="coerce")
        df.dropna(subset=["date"], inplace=True)
    else:
        logger.warning("No date column — building from month column.")
        if "month" in df.columns:
            # Use month + sequential year to spread dates realistically
            df = df.reset_index(drop=True)
            df["_yr"] = 2015 + (df.index // 12)
            df["_mo"] = df["month"].astype(int).clip(1, 12)
            df["date"] = pd.to_datetime(
                df["_yr"].astype(str) + "-" + df["_mo"].astype(str).str.zfill(2) + "-01",
                errors="coerce"
            )
            df.drop(columns=["_yr", "_mo"], inplace=True)
            df["date"] = df["date"].fillna(pd.Timestamp("2020-01-01"))
        else:
            base = pd.Timestamp("2015-01-01")
            df["date"] = [base + pd.Timedelta(days=i % 3650) for i in range(len(df))]

    if "city" not in df.columns:
        df["city"] = "Unknown"
    if "state" not in df.columns:
        df["state"] = "Unknown"

    df.sort_values("date", inplace=True)
    df.reset_index(drop=True, inplace=True)
    logger.info(f"After cleaning: {len(df):,} rows remain")
    return df


def feature_engineer(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["temp_range"] = df["temp_max"] - df["temp_min"]
    df["temp_mean"]  = (df["temp_max"] + df["temp_min"]) / 2

    df["month"]      = df["date"].dt.month
    df["is_monsoon"] = df["month"].isin([6, 7, 8, 9]).astype(int)

    monthly_mean       = df.groupby("month")["temp_mean"].transform("mean")
    df["temp_anomaly"] = df["temp_mean"] - monthly_mean

    df["humidity_index"] = (df["humidity"] * df["temp_mean"]) / 100
    df["pressure_diff"]  = df["pressure"].diff().fillna(0)
    df["heat_index"]     = df.apply(_heat_index, axis=1)

    df["month_sin"] = np.sin(2 * np.pi * df["month"] / 12)
    df["month_cos"] = np.cos(2 * np.pi * df["month"] / 12)

    return df


def _heat_index(row) -> float:
    T, H = row["temp_mean"], row["humidity"]
    if T < 27 or H < 40:
        return T
    hi = (-8.78469475556
          + 1.61139411    * T
          + 2.33854883889 * H
          - 0.14611605    * T * H
          - 0.012308094   * T**2
          - 0.016424828   * H**2
          + 0.002211732   * T**2 * H
          + 0.00072546    * T   * H**2
          - 0.000003582   * T**2 * H**2)
    return round(hi, 2)


def _auto_label(row) -> int:
    """
    IMD threshold labelling → consecutive integers for XGBoost.
    0=Normal, 1=Heavy Rainfall, 2=Heatwave, 3=High Wind Event
    """
    if row.get("rainfall",  0) >= 64.5: return 1
    if row.get("temp_max",  0) >= 40.0: return 2
    if row.get("wind_speed",0) >= 40.0: return 3
    return 0


def encode_labels(df: pd.DataFrame) -> pd.DataFrame:
    if "extreme_event" in df.columns:
        df["extreme_event"] = df["extreme_event"].astype(str).str.strip()
        df["label"] = df["extreme_event"].map(LABEL_MAP)
        mask = df["label"].isna()
        if mask.sum() > 0:
            logger.warning(f"{mask.sum()} rows had unrecognised labels — auto-labelling.")
            df.loc[mask, "label"] = df[mask].apply(_auto_label, axis=1)
        df["label"] = df["label"].astype(int)
    else:
        logger.info("No 'extreme_event' column — generating labels from IMD thresholds.")
        df["label"] = df.apply(_auto_label, axis=1)
        df["extreme_event"] = df["label"].map(LABEL_INV)

    dist = df["label"].value_counts().to_dict()
    logger.info(f"Label distribution: { {LABEL_INV.get(k, k): v for k,v in dist.items()} }")
    return df


def build_features(df: pd.DataFrame):
    X = df[FEATURE_COLS].copy().fillna(0)
    y = df["label"].values if "label" in df.columns else np.zeros(len(df))
    return X, y


def run_pipeline(path: str) -> pd.DataFrame:
    df = load_csv(path)
    df = normalise_columns(df)
    df = clean(df)
    df = feature_engineer(df)
    df = encode_labels(df)
    logger.info(f"✅ Pipeline complete — {len(df):,} rows, {len(df.columns)} columns")
    return df