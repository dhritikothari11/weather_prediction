from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging
import os

from app.api.routes import router
from app.models.database import init_db
from app.configs.settings import get_settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(levelname)s  %(message)s")
logger = logging.getLogger(__name__)

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    description="AI-Based Extreme Weather Prediction and Risk Intelligence System",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")


@app.on_event("startup")
def startup():
    # Only database/ and models/ need to exist at runtime
    os.makedirs("database", exist_ok=True)
    os.makedirs("models",   exist_ok=True)
    os.makedirs("logs",     exist_ok=True)
    init_db()

    csv_path = settings.DATA_PATH
    if os.path.exists(csv_path):
        logger.info(f"✅  Dataset found: {csv_path}")
    else:
        logger.warning(
            f"⚠️   Dataset NOT found at: {csv_path}\n"
            f"     → Copy your Kaggle CSV into backend/database/ and name it weather_data.csv\n"
            f"     → Then run:  python -m app.training.train"
        )

    logger.info(f"🌩  {settings.APP_NAME} v{settings.VERSION} started")


@app.get("/", tags=["Root"])
def root():
    return {
        "app":     settings.APP_NAME,
        "version": settings.VERSION,
        "docs":    "/docs",
        "status":  "running",
    }


@app.get("/health", tags=["Health"])
def health():
    csv_ok   = os.path.exists(settings.DATA_PATH)
    model_ok = os.path.exists(os.path.join(settings.MODEL_DIR, "best_model.joblib"))
    return {
        "status":       "healthy",
        "csv_found":    csv_ok,
        "model_trained": model_ok,
        "csv_path":     settings.DATA_PATH,
    }
