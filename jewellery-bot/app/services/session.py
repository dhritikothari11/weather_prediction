"""
Session service — stores per-user state in Redis.
TTL: 30 minutes of inactivity.
"""
import json
import logging
from enum import Enum
from typing import Optional

import redis.asyncio as aioredis
from app.config import settings

logger = logging.getLogger(__name__)

SESSION_TTL = 1800  # 30 minutes
_redis: Optional[aioredis.Redis] = None


class UserState(str, Enum):
    IDLE = "idle"
    IMAGE_RECEIVED = "image_received"
    DIAMOND_CARAT = "diamond_carat"
    DIAMOND_CUT = "diamond_cut"
    DIAMOND_COLOR = "diamond_color"
    DIAMOND_CLARITY = "diamond_clarity"


async def init_redis():
    global _redis
    _redis = await aioredis.from_url(settings.REDIS_URL, decode_responses=True)
    logger.info("Redis connected.")


def get_redis() -> aioredis.Redis:
    if _redis is None:
        raise RuntimeError("Redis not initialised — call init_redis() at startup.")
    return _redis


class SessionService:

    def _key(self, phone: str) -> str:
        return f"session:{phone}"

    async def get(self, phone: str) -> dict:
        r = get_redis()
        raw = await r.get(self._key(phone))
        if raw:
            return json.loads(raw)
        return {"state": UserState.IDLE}

    async def set(self, phone: str, data: dict):
        r = get_redis()
        await r.setex(self._key(phone), SESSION_TTL, json.dumps(data))

    async def delete(self, phone: str):
        r = get_redis()
        await r.delete(self._key(phone))
