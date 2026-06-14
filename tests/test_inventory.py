from __future__ import annotations

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine

from analytics_worker.repositories.agg_repository import AggregationRepository
from analytics_worker.services.aggregation_service import AggregationService
from inventory_api.repositories.stock_repository import OperationInput, StockRepository
from shared.events import CHANNEL_RECEIPT, InventoryEvent
from tests.helpers import unique_code


@pytest.mark.asyncio
async def test_stock_repository_calculates_balances(engine: AsyncEngine, clean_tables):
    warehouse = unique_code("WH")
    sku = unique_code("SKU")

    async with engine.begin() as conn:
        repo = StockRepository(conn)
        await repo.insert_event(
            CHANNEL_RECEIPT,
            OperationInput(sku=sku, qty=50, warehouse=warehouse),
        )
        await repo.insert_event(
            CHANNEL_RECEIPT,
            OperationInput(sku=sku, qty=10, warehouse=warehouse),
        )

    async with engine.connect() as conn:
        repo = StockRepository(conn)
        rows = await repo.get_stock(warehouse, sku)

    assert len(rows) == 1
    assert rows[0].qty == 60


@pytest.mark.asyncio
async def test_stock_summary_uses_group_by(engine: AsyncEngine, clean_tables):
    wh1 = unique_code("WH1")
    wh2 = unique_code("WH2")
    sku_a = unique_code("A")
    sku_b = unique_code("B")

    async with engine.begin() as conn:
        repo = StockRepository(conn)
        await repo.insert_event(CHANNEL_RECEIPT, OperationInput(sku=sku_a, qty=40, warehouse=wh1))
        await repo.insert_event(CHANNEL_RECEIPT, OperationInput(sku=sku_b, qty=20, warehouse=wh1))
        await repo.insert_event(CHANNEL_RECEIPT, OperationInput(sku=sku_a, qty=30, warehouse=wh2))

    async with engine.connect() as conn:
        summary = await StockRepository(conn).get_summary(top_n=2)

    warehouses = {item["warehouse"]: item for item in summary["warehouses"]}
    assert warehouses[wh1]["total_qty"] == 60
    assert warehouses[wh1]["sku_count"] == 2
    assert warehouses[wh2]["total_qty"] == 30
    assert summary["top_skus"][0]["sku"] == sku_a


@pytest.mark.asyncio
async def test_worker_updates_existing_aggregate(engine: AsyncEngine, clean_tables):
    warehouse = unique_code("WH")
    sku = unique_code("SKU")
    event = InventoryEvent(
        event_id=1,
        event_type=CHANNEL_RECEIPT,
        sku=sku,
        warehouse=warehouse,
        qty=25,
    )

    service = AggregationService(engine)
    await service.handle_event(event)
    await service.handle_event(event)

    async with engine.connect() as conn:
        qty = await AggregationRepository(conn).get_qty(warehouse, sku)

    assert qty == 50
