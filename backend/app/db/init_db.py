from __future__ import annotations

import logging

from sqlalchemy.ext.asyncio import AsyncEngine

import app.models  # noqa: F401 — register models with Base.metadata

from app.db.base import Base

logger = logging.getLogger(__name__)


async def init_db(engine: AsyncEngine) -> None:
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    logger.info("database_tables_initialized")
