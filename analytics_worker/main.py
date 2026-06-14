from __future__ import annotations

import asyncio
import logging

from analytics_worker.services.aggregation_service import AggregationService
from analytics_worker.subscribers.redis_subscriber import create_subscriber
from shared.db.engine import create_engine, init_db
from shared.redis_client import create_redis

logger = logging.getLogger(__name__)


async def _run() -> None:
    logging.basicConfig(level=logging.INFO)

    engine = create_engine()
    redis = await create_redis()
    await init_db(engine)

    service = AggregationService(engine)
    subscriber = await create_subscriber(redis, service)

    try:
        await subscriber.run()
    finally:
        await subscriber.close()
        await redis.aclose()
        await engine.dispose()


def main() -> None:
    try:
        asyncio.run(_run())
    except KeyboardInterrupt:
        logger.info("analytics_worker stopped")


if __name__ == "__main__":
    main()
