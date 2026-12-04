"""Pytest fixtures for Staffora backend foundation and Phase 2 tests."""

from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import Settings
from app.core.rate_limit import rate_limiter
from app.database import models as _models  # noqa: F401
from app.database.base import Base
from app.database.session import get_db
from app.main import create_app
from app.modules.rbac.service import ensure_rbac_seeded


@pytest.fixture(autouse=True)
def _reset_rate_limiter() -> None:
    """Ensure rate-limiter local fallback state is isolated between tests."""
    rate_limiter.reset()


@pytest.fixture
def test_settings() -> Settings:
    """Return isolated test settings with unconfigured external services."""
    return Settings(
        app_env="test",
        app_debug=False,
        database_url=None,
        database_direct_url=None,
        redis_url=None,
        jwt_secret_key="test-secret-key-at-least-32-bytes-long",
        cookie_secure=False,
    )


@pytest.fixture
async def db_engine() -> AsyncIterator[AsyncEngine]:
    """Provide an isolated in-memory SQLite async engine with seeded RBAC."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        async with session.begin():
            await ensure_rbac_seeded(session)

    try:
        yield engine
    finally:
        await engine.dispose()


@pytest.fixture
async def db_session(db_engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    """Provide an async session for direct DB assertions in tests."""
    factory = async_sessionmaker(bind=db_engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        yield session


@pytest.fixture
async def client(test_settings: Settings, db_engine: AsyncEngine) -> AsyncIterator[AsyncClient]:
    """Provide an AsyncClient wired to FastAPI with per-request transactional DB."""
    rate_limiter.reset()
    app = create_app(test_settings)
    factory = async_sessionmaker(bind=db_engine, class_=AsyncSession, expire_on_commit=False)

    async def _override_get_db() -> AsyncIterator[AsyncSession]:
        async with factory() as session:
            async with session.begin():
                yield session

    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as async_client:
        yield async_client
