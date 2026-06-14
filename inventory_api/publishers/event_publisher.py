from __future__ import annotations

import redis.asyncio as aioredis

from shared.events import InventoryEvent


class EventPublisher:
    def __init__(self, redis: aioredis.Redis) -> None:
        self._redis = redis

    async def publish(self, channel: str, event: InventoryEvent) -> None:
        await self._redis.publish(channel, event.to_json())
