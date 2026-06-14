from __future__ import annotations

import redis.asyncio as aioredis

from shared.config import settings


async def create_redis() -> aioredis.Redis:
    return aioredis.from_url(settings.redis_url, decode_responses=True)
