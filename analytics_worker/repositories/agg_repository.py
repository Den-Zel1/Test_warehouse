from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncConnection

from shared.db.tables import stock_agg
from shared.events import CHANNEL_ISSUE, CHANNEL_RECEIPT, InventoryEvent


class AggregationRepository:
    def __init__(self, conn: AsyncConnection) -> None:
        self._conn = conn

    async def apply_event(self, event: InventoryEvent) -> int:
        delta = event.qty if event.event_type == CHANNEL_RECEIPT else -event.qty

        existing = await self._conn.execute(
            select(stock_agg.c.id, stock_agg.c.qty).where(
                stock_agg.c.warehouse == event.warehouse,
                stock_agg.c.sku == event.sku,
            )
        )
        row = existing.first()
        new_qty = (int(row.qty) if row else 0) + delta

        if row:
            await self._conn.execute(
                stock_agg.update()
                .where(stock_agg.c.id == row.id)
                .values(qty=new_qty)
            )
            return new_qty

        stmt = (
            pg_insert(stock_agg)
            .values(warehouse=event.warehouse, sku=event.sku, qty=new_qty)
            .on_conflict_do_update(
                index_elements=["warehouse", "sku"],
                set_={"qty": stock_agg.c.qty + delta},
            )
            .returning(stock_agg.c.qty)
        )
        result = await self._conn.execute(stmt)
        return int(result.scalar_one())

    async def get_qty(self, warehouse: str, sku: str) -> int | None:
        result = await self._conn.execute(
            select(stock_agg.c.qty).where(
                stock_agg.c.warehouse == warehouse,
                stock_agg.c.sku == sku,
            )
        )
        row = result.scalar_one_or_none()
        return int(row) if row is not None else None
