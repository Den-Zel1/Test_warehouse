-- Initial schema for warehouse services

CREATE TABLE IF NOT EXISTS stock_events (
    id          BIGSERIAL PRIMARY KEY,
    event_type  VARCHAR(32) NOT NULL,
    sku         VARCHAR(64) NOT NULL,
    warehouse   VARCHAR(64) NOT NULL,
    qty         INTEGER NOT NULL CHECK (qty > 0),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_stock_events_warehouse_sku
    ON stock_events (warehouse, sku);

CREATE TABLE IF NOT EXISTS stock_agg (
    id          BIGSERIAL PRIMARY KEY,
    warehouse   VARCHAR(64) NOT NULL,
    sku         VARCHAR(64) NOT NULL,
    qty         INTEGER NOT NULL DEFAULT 0,
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_stock_agg_warehouse_sku UNIQUE (warehouse, sku)
);

CREATE INDEX IF NOT EXISTS ix_stock_agg_warehouse
    ON stock_agg (warehouse);
