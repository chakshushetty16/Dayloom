"""Isolated API test fixtures; the developer .env and PostgreSQL are never used."""

from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from cryptography.fernet import Fernet
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app import models  # noqa: F401
from app.core.config import Settings, get_settings
from app.db.base import Base
from app.db.session import get_db_session
from app.main import create_app


@pytest.fixture
def test_settings() -> Settings:
    return Settings(
        _env_file=None,
        app_env="test",
        secret_key="test-only-secret-key-with-more-than-32-chars",
        google_client_id="test-client-id",
        google_client_secret="test-client-secret",
        google_redirect_uri="http://testserver/api/v1/auth/google/callback",
        google_drive_redirect_uri="http://testserver/api/v1/integrations/google/drive/callback",
        google_token_encryption_key=Fernet.generate_key().decode(),
        drive_credentials_encryption_key=Fernet.generate_key().decode(),
        frontend_url="http://frontend.test",
        cors_origins=["http://frontend.test"],
    )


@pytest_asyncio.fixture
async def test_database():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield factory
    await engine.dispose()


@pytest_asyncio.fixture
async def client(test_settings: Settings, test_database) -> AsyncIterator[AsyncClient]:
    app = create_app(test_settings)
    app.state.test_session_factory = test_database

    async def override_db() -> AsyncIterator[AsyncSession]:
        async with test_database() as session:
            yield session

    async def override_settings() -> Settings:
        return test_settings

    app.dependency_overrides[get_settings] = override_settings
    app.dependency_overrides[get_db_session] = override_db
    async with app.router.lifespan_context(app):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as test_client:
            yield test_client
