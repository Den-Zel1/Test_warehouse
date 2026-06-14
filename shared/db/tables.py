from __future__ import annotations

from sqlalchemy import (
    BigInteger,
    Column,
    DateTime,
    Integer,
    MetaData,
    String,
    Table,
    UniqueConstraint,
    func,
)

metadata = MetaData()

stock_events = Table(
    "stock_events",
    metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    Column("event_type", String(32), nullable=False),
    Column("sku", String(64), nullable=False),
    Column("warehouse", String(64), nullable=False),
    Column("qty", Integer, nullable=False),
    Column("created_at", DateTime(timezone=True), server_default=func.now(), nullable=False),
)

stock_agg = Table(
    "stock_agg",
    metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    Column("warehouse", String(64), nullable=False),
    Column("sku", String(64), nullable=False),
    Column("qty", Integer, nullable=False, server_default="0"),
    Column(
        "updated_at",
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    ),
    UniqueConstraint("warehouse", "sku", name="uq_stock_agg_warehouse_sku"),
)
