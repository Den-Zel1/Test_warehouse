from __future__ import annotations

import asyncio

import pytest
import redis.asyncio as aioredis
from sqlalchemy.ext.asyncio import AsyncEngine

from analytics_worker.services.aggregation_service import AggregationService
from analytics_worker.subscribers.redis_subscriber import create_subscriber
from analytics_worker.repositories.agg_repository import AggregationRepository
from shared.events import CHANNEL_RECEIPT, InventoryEvent
from tests.helpers import unique_code


@pytest.mark.asyncio
async def test_redis_message_is_processed(
    engine: AsyncEngine,
    redis_url: str,
    clean_tables,
):
    warehouse = unique_code("WH")
    sku = unique_code("SKU")
    redis = aioredis.from_url(redis_url, decode_responses=True)
    service = AggregationService(engine)
    subscriber = await create_subscriber(redis, service)

    worker_task = asyncio.create_task(subscriber.run())
    await asyncio.sleep(0.2)

    event = InventoryEvent(
        event_id=99,
        event_type=CHANNEL_RECEIPT,
        sku=sku,
        warehouse=warehouse,
        qty=15,
    )
    await redis.publish(CHANNEL_RECEIPT, event.to_json())
    await asyncio.sleep(0.5)

    worker_task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await worker_task
    await subscriber.close()
    await redis.aclose()

    async with engine.connect() as conn:
        qty = await AggregationRepository(conn).get_qty(warehouse, sku)

    assert qty == 15
