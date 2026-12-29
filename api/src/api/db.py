"""Async SQLAlchemy engine and session factory.

The engine is created lazily and connects on first use, so the app starts
(and non-database routes work) even when PostgreSQL is down.
"""

import os
from collections.abc import AsyncIterator
from functools import lru_cache

from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine


class MissingDatabaseUrlError(RuntimeError):
    """DATABASE_URL is not set."""


def get_database_url() -> str:
    """Return DATABASE_URL with the psycopg 3 driver (plain postgresql:// is normalised)."""
    raw = os.getenv("DATABASE_URL")
    if not raw:
        raise MissingDatabaseUrlError("DATABASE_URL is not set")
    url = make_url(raw)
    if url.drivername in ("postgresql", "postgres"):
        url = url.set(drivername="postgresql+psycopg")
    return url.render_as_string(hide_password=False)


@lru_cache
def get_engine() -> AsyncEngine:
    return create_async_engine(get_database_url(), pool_pre_ping=True)


@lru_cache
def get_sessionmaker() -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(get_engine(), expire_on_commit=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency: one session per request; the caller commits."""
    async with get_sessionmaker()() as session:
        yield session


async def dispose_engine() -> None:
    """Close pooled connections (app shutdown). No-op if the engine was never created."""
    if get_engine.cache_info().currsize:
        await get_engine().dispose()
        get_engine.cache_clear()
        get_sessionmaker.cache_clear()
