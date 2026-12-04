"""Celery maintenance tasks (expired session cleanup)."""

import asyncio
from datetime import UTC, datetime

from sqlalchemy import delete

from app.core.celery_app import celery_app
from app.core.config import get_settings
from app.database.session import get_session_factory, init_db_engine
from app.modules.auth.models import RefreshToken


async def _cleanup_expired_tokens_async() -> int:
    init_db_engine(get_settings())
    factory = get_session_factory()
    now = datetime.now(UTC)
    async with factory() as session:
        async with session.begin():
            res = await session.execute(delete(RefreshToken).where(RefreshToken.expires_at < now))
            return int(res.rowcount or 0)


@celery_app.task(name="app.workers.maintenance_tasks.cleanup_expired_sessions")
def cleanup_expired_sessions() -> int:
    """Purge expired refresh tokens."""
    return asyncio.run(_cleanup_expired_tokens_async())
