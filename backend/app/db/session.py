from __future__ import annotations

import ssl
from functools import lru_cache
from typing import AsyncIterator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings
from app.core.exceptions import DatabaseConfigurationError, DatabaseUnavailableError


@lru_cache(maxsize=1)
def _ssl_context() -> ssl.SSLContext:
    return ssl.create_default_context()


@lru_cache(maxsize=1)
def get_engine() -> AsyncEngine:
    settings = get_settings()
    database_url = settings.get_database_url()
    if not database_url:
        raise DatabaseConfigurationError("DATABASE_URL is not configured. Add it to backend/.env before using the database.")

    return create_async_engine(
        database_url,
        echo=settings.DEBUG,
        pool_pre_ping=True,
        pool_recycle=1800,
        pool_size=5,
        max_overflow=10,
        connect_args={"ssl": _ssl_context()},
    )


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(bind=get_engine(), class_=AsyncSession, expire_on_commit=False)


async def get_db() -> AsyncIterator[AsyncSession]:
    session_factory = get_session_factory()
    async with session_factory() as session:
        yield session


async def ping_database() -> None:
    try:
        engine = get_engine()
    except DatabaseConfigurationError as exc:
        raise DatabaseUnavailableError(str(exc)) from exc

    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
    except Exception as exc:
        raise DatabaseUnavailableError(f"Database connectivity check failed: {exc}") from exc


async def dispose_engine() -> None:
    try:
        engine = get_engine()
    except DatabaseConfigurationError:
        return
    await engine.dispose()
