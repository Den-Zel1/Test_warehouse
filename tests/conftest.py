from __future__ import annotations

import pytest
import pytest_asyncio
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from shared.config import settings
from shared.db.engine import init_db
from shared.db.tables import stock_agg, stock_events


@pytest.fixture(scope="session")
def database_url() -> str:
    return settings.database_url


@pytest.fixture(scope="session")
def redis_url() -> str:
    return settings.redis_url


@pytest_asyncio.fixture
async def engine(database_url: str) -> AsyncEngine:
    engine = create_async_engine(database_url, pool_pre_ping=True)
    await init_db(engine)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def clean_tables(engine: AsyncEngine):
    async with engine.begin() as conn:
        await conn.execute(delete(stock_agg))
        await conn.execute(delete(stock_events))
    yield
