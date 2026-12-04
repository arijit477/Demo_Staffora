"""Async SQLAlchemy 2.0 engine, session lifecycle, and RLS context helpers."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import Settings, get_settings
from app.core.exceptions import TenantIsolationError

_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def prepare_asyncpg_url(raw_url: str) -> tuple[str, dict[str, object]]:
    """Normalize standard PostgreSQL/Neon URLs for SQLAlchemy + asyncpg."""
    parsed = urlparse(raw_url)
    scheme = parsed.scheme
    if scheme in {"postgresql", "postgres", "postgresql+psycopg", "postgresql+psycopg2"}:
        scheme = "postgresql+asyncpg"

    connect_args: dict[str, object] = {}
    if scheme.startswith("postgresql"):
        # Disable asyncpg prepared statement cache for Neon PgBouncer transaction pooling.
        connect_args["statement_cache_size"] = 0

    filtered_query: list[tuple[str, str]] = []
    for key, val in parse_qsl(parsed.query, keep_blank_values=True):
        lower_key = key.lower()
        if lower_key == "sslmode":
            if val.lower() in {"require", "verify-ca", "verify-full"}:
                connect_args["ssl"] = "require"
            continue
        if lower_key == "channel_binding":
            continue
        filtered_query.append((key, val))

    normalized = urlunparse(parsed._replace(scheme=scheme, query=urlencode(filtered_query)))
    return normalized, connect_args


def init_db_engine(settings: Settings | None = None) -> AsyncEngine | None:
    """Initialise the async SQLAlchemy engine if DATABASE_URL is configured."""
    global _engine, _session_factory
    cfg = settings or get_settings()
    if not cfg.database_url:
        _engine = None
        _session_factory = None
        return None

    db_url, connect_args = prepare_asyncpg_url(cfg.database_url)

    _engine = create_async_engine(
        db_url,
        pool_size=cfg.database_pool_size,
        max_overflow=cfg.database_max_overflow,
        pool_pre_ping=True,
        pool_recycle=300,
        connect_args=connect_args,
    )
    _session_factory = async_sessionmaker(
        bind=_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )
    return _engine


async def close_db_engine() -> None:
    """Dispose the async database engine on application shutdown."""
    global _engine, _session_factory
    if _engine is not None:
        await _engine.dispose()
    _engine = None
    _session_factory = None


def get_db_engine() -> AsyncEngine | None:
    """Return the active async engine, or None if unconfigured."""
    return _engine


def get_session_factory() -> async_sessionmaker[AsyncSession] | None:
    """Return the active async session factory, or None if unconfigured."""
    return _session_factory


async def set_rls_user_context(session: AsyncSession, user_id: UUID) -> None:
    """Bind transaction-local PostgreSQL user context (`app.current_user_id`)."""
    bind = session.get_bind()
    if bind is not None and bind.dialect.name == "postgresql":
        await session.execute(
            text("SELECT set_config('app.current_user_id', :user_id, true)"),
            {"user_id": str(user_id)},
        )


async def set_rls_tenant_context(session: AsyncSession, business_id: UUID) -> None:
    """Bind transaction-local PostgreSQL RLS context (`app.current_business_id`)."""
    bind = session.get_bind()
    if bind is not None and bind.dialect.name == "postgresql":
        await session.execute(
            text("SELECT set_config('app.current_business_id', :business_id, true)"),
            {"business_id": str(business_id)},
        )


@asynccontextmanager
async def get_db_session(business_id: UUID | None = None) -> AsyncIterator[AsyncSession]:
    """Provide an async transactional session, optionally bound to a tenant RLS context."""
    if _session_factory is None:
        raise TenantIsolationError("Database is not configured.")

    async with _session_factory() as session:
        async with session.begin():
            if business_id is not None:
                await set_rls_tenant_context(session, business_id)
            yield session


async def get_db() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency yielding a transaction-scoped AsyncSession."""
    if _session_factory is None:
        raise TenantIsolationError("Database is not configured.")

    async with _session_factory() as session:
        async with session.begin():
            yield session
