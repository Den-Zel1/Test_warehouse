from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from shared.config import settings


def create_engine() -> AsyncEngine:
    return create_async_engine(settings.database_url, pool_pre_ping=True)


async def init_db(engine: AsyncEngine) -> None:
    from shared.db.tables import metadata

    async with engine.begin() as conn:
        await conn.run_sync(metadata.create_all)
