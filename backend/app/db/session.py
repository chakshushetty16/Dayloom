"""Lazy async SQLAlchemy engine and request-scoped sessions."""

from collections.abc import AsyncIterator
from functools import lru_cache

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings


def create_engine_for_url(url: str):
    return create_async_engine(url, pool_pre_ping=True)


@lru_cache(maxsize=1)
def get_session_factory() -> async_sessionmaker[AsyncSession] | None:
    url = get_settings().database_url_value
    if not url:
        return None
    return async_sessionmaker(create_engine_for_url(url), expire_on_commit=False)


async def dispose_engine() -> None:
    factory = get_session_factory()
    if factory is not None:
        await factory.kw["bind"].dispose()
    get_session_factory.cache_clear()


async def get_db_session() -> AsyncIterator[AsyncSession]:
    factory = get_session_factory()
    if factory is None:
        raise HTTPException(status_code=503, detail="Database is not configured")
    async with factory() as session:
        yield session
