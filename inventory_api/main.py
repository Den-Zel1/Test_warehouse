from __future__ import annotations

import asyncio
import logging

from aiohttp import web

from inventory_api.handlers.routes import InventoryHandlers
from inventory_api.publishers.event_publisher import EventPublisher
from inventory_api.services.inventory_service import InventoryService
from shared.config import settings
from shared.db.engine import create_engine, init_db
from shared.redis_client import create_redis

logger = logging.getLogger(__name__)


async def create_app() -> web.Application:
    engine = create_engine()
    redis = await create_redis()
    await init_db(engine)

    publisher = EventPublisher(redis)
    service = InventoryService(engine, publisher)
    handlers = InventoryHandlers(service)

    app = web.Application()
    app["engine"] = engine
    app["redis"] = redis
    app.router.add_post("/receipts", handlers.create_receipt)
    app.router.add_post("/issues", handlers.create_issue)
    app.router.add_get("/stock", handlers.get_stock)
    app.router.add_get("/stock/summary", handlers.get_summary)
    return app


async def _run() -> None:
    logging.basicConfig(level=logging.INFO)
    app = await create_app()
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, settings.api_host, settings.api_port)
    await site.start()
    logger.info("inventory_api listening on %s:%s", settings.api_host, settings.api_port)

    try:
        await asyncio.Event().wait()
    finally:
        await app["redis"].aclose()
        await app["engine"].dispose()
        await runner.cleanup()


def main() -> None:
    asyncio.run(_run())


if __name__ == "__main__":
    main()
