from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy import case, func, insert, select
from sqlalchemy.ext.asyncio import AsyncConnection

from shared.db.tables import stock_events
from shared.events import CHANNEL_ISSUE, CHANNEL_RECEIPT


@dataclass(frozen=True)
class OperationInput:
    sku: str
    qty: int
    warehouse: str


@dataclass(frozen=True)
class StockRow:
    warehouse: str
    sku: str
    qty: int


@dataclass(frozen=True)
class WarehouseSummary:
    warehouse: str
    total_qty: int
    sku_count: int


@dataclass(frozen=True)
class SkuTopRow:
    sku: str
    total_qty: int


class StockRepository:
    def __init__(self, conn: AsyncConnection) -> None:
        self._conn = conn

    async def insert_event(self, event_type: str, operation: OperationInput) -> int:
        stmt = (
            insert(stock_events)
            .values(
                event_type=event_type,
                sku=operation.sku,
                warehouse=operation.warehouse,
                qty=operation.qty,
            )
            .returning(stock_events.c.id)
        )
        result = await self._conn.execute(stmt)
        return int(result.scalar_one())

    async def get_stock(
        self,
        warehouse: str,
        sku: str | None = None,
    ) -> list[StockRow]:
        signed_qty = case(
            (stock_events.c.event_type == CHANNEL_RECEIPT, stock_events.c.qty),
            else_=-stock_events.c.qty,
        )
        inner = (
            select(
                stock_events.c.warehouse,
                stock_events.c.sku,
                func.sum(signed_qty).label("qty"),
            )
            .where(stock_events.c.warehouse == warehouse)
            .group_by(stock_events.c.warehouse, stock_events.c.sku)
        )
        if sku is not None:
            inner = inner.where(stock_events.c.sku == sku)

        per_pair = inner.subquery("per_pair")
        stmt = select(per_pair.c.warehouse, per_pair.c.sku, per_pair.c.qty)
        rows = await self._conn.execute(stmt)
        return [
            StockRow(warehouse=row.warehouse, sku=row.sku, qty=int(row.qty))
            for row in rows
            if int(row.qty) != 0
        ]

    async def get_summary(self, top_n: int = 5) -> dict[str, Any]:
        signed_qty = case(
            (stock_events.c.event_type == CHANNEL_RECEIPT, stock_events.c.qty),
            else_=-stock_events.c.qty,
        )

        per_pair = (
            select(
                stock_events.c.warehouse,
                stock_events.c.sku,
                func.sum(signed_qty).label("qty"),
            )
            .group_by(stock_events.c.warehouse, stock_events.c.sku)
        ).subquery("per_pair")

        warehouses_stmt = (
            select(
                per_pair.c.warehouse,
                func.sum(per_pair.c.qty).label("total_qty"),
                func.count(per_pair.c.sku).label("sku_count"),
            )
            .where(per_pair.c.qty != 0)
            .group_by(per_pair.c.warehouse)
            .order_by(per_pair.c.warehouse)
        )
        warehouse_rows = await self._conn.execute(warehouses_stmt)

        per_sku = (
            select(
                per_pair.c.sku,
                func.sum(per_pair.c.qty).label("total_qty"),
            )
            .where(per_pair.c.qty != 0)
            .group_by(per_pair.c.sku)
        ).subquery("per_sku")

        top_skus_stmt = (
            select(per_sku.c.sku, per_sku.c.total_qty)
            .order_by(per_sku.c.total_qty.desc(), per_sku.c.sku)
            .limit(top_n)
        )
        top_rows = await self._conn.execute(top_skus_stmt)

        return {
            "warehouses": [
                {
                    "warehouse": row.warehouse,
                    "total_qty": int(row.total_qty),
                    "sku_count": int(row.sku_count),
                }
                for row in warehouse_rows
            ],
            "top_skus": [
                {"sku": row.sku, "total_qty": int(row.total_qty)}
                for row in top_rows
            ],
        }
