"""
JewelBot — WhatsApp AI assistant for jewellery businesses
FastAPI entry point
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes import webhook, health, diamond
from app.services.redis_client import init_redis
from app.config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown hooks."""
    logger.info("Starting JewelBot...")
    await init_redis()
    yield
    logger.info("JewelBot shutting down.")


app = FastAPI(
    title="JewelBot API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.include_router(webhook.router)
app.include_router(diamond.router)
app.include_router(health.router)
