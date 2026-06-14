from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable

import redis.asyncio as aioredis

from analytics_worker.services.aggregation_service import AggregationService
from shared.events import (
    CHANNEL_ISSUE,
    CHANNEL_RECEIPT,
    InventoryEvent,
)

logger = logging.getLogger(__name__)

EventHandler = Callable[[InventoryEvent], Awaitable[None]]


class RedisSubscriber:
    def __init__(
        self,
        redis: aioredis.Redis,
        handler: EventHandler,
        channels: tuple[str, ...] = (CHANNEL_RECEIPT, CHANNEL_ISSUE),
    ) -> None:
        self._redis = redis
        self._handler = handler
        self._channels = channels
        self._pubsub = redis.pubsub()

    async def run(self) -> None:
        await self._pubsub.subscribe(*self._channels)
        logger.info("Subscribed to channels: %s", ", ".join(self._channels))

        while True:
            message = await self._pubsub.get_message(
                ignore_subscribe_messages=True,
                timeout=1.0,
            )
            if message is None:
                await asyncio.sleep(0.01)
                continue
            if message.get("type") != "message":
                continue

            await self._process_message(message)

    async def _process_message(self, message: dict) -> None:
        channel = message.get("channel")
        data = message.get("data")
        if not isinstance(data, str):
            logger.warning("Skip non-text message on channel=%s", channel)
            return

        try:
            event = InventoryEvent.from_json(data)
        except (ValueError, TypeError) as exc:
            logger.warning("Invalid event on channel=%s: %s", channel, exc)
            return

        await self._handler(event)

    async def close(self) -> None:
        await self._pubsub.unsubscribe(*self._channels)
        await self._pubsub.aclose()


async def create_subscriber(
    redis: aioredis.Redis,
    service: AggregationService,
) -> RedisSubscriber:
    async def on_event(event: InventoryEvent) -> None:
        await service.handle_event(event)

    return RedisSubscriber(redis, on_event)
