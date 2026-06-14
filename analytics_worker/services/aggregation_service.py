from __future__ import annotations

import logging

from sqlalchemy.ext.asyncio import AsyncEngine

from analytics_worker.repositories.agg_repository import AggregationRepository
from shared.events import InventoryEvent

logger = logging.getLogger(__name__)


class AggregationService:
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def handle_event(self, event: InventoryEvent) -> int:
        async with self._engine.begin() as conn:
            repo = AggregationRepository(conn)
            qty = await repo.apply_event(event)

        logger.info(
            "Updated stock_agg warehouse=%s sku=%s qty=%s",
            event.warehouse,
            event.sku,
            qty,
        )
        return qty
