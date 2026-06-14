from __future__ import annotations

from dataclasses import asdict
from typing import Any

from sqlalchemy.ext.asyncio import AsyncEngine

from inventory_api.publishers.event_publisher import EventPublisher
from inventory_api.repositories.stock_repository import OperationInput, StockRepository
from shared.events import CHANNEL_ISSUE, CHANNEL_RECEIPT, InventoryEvent


class InventoryService:
    def __init__(self, engine: AsyncEngine, publisher: EventPublisher) -> None:
        self._engine = engine
        self._publisher = publisher

    async def create_receipt(self, operation: OperationInput) -> dict[str, Any]:
        return await self._create_operation(CHANNEL_RECEIPT, operation)

    async def create_issue(self, operation: OperationInput) -> dict[str, Any]:
        return await self._create_operation(CHANNEL_ISSUE, operation)

    async def _create_operation(
        self,
        event_type: str,
        operation: OperationInput,
    ) -> dict[str, Any]:
        async with self._engine.begin() as conn:
            repo = StockRepository(conn)
            event_id = await repo.insert_event(event_type, operation)

        event = InventoryEvent(
            event_id=event_id,
            event_type=event_type,
            sku=operation.sku,
            warehouse=operation.warehouse,
            qty=operation.qty,
        )
        await self._publisher.publish(event_type, event)

        return {
            "event_id": event_id,
            "event_type": event_type,
            **asdict(operation),
        }

    async def get_stock(self, warehouse: str, sku: str | None = None) -> list[dict[str, Any]]:
        async with self._engine.connect() as conn:
            repo = StockRepository(conn)
            rows = await repo.get_stock(warehouse, sku)
        return [asdict(row) for row in rows]

    async def get_summary(self, top_n: int = 5) -> dict[str, Any]:
        async with self._engine.connect() as conn:
            repo = StockRepository(conn)
            return await repo.get_summary(top_n=top_n)
