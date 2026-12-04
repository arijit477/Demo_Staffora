"""Celery tasks for durable, tenant-isolated notification outbox dispatch."""

import asyncio
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, text, update

from app.core.celery_app import celery_app
from app.core.config import get_settings
from app.database.session import get_session_factory, init_db_engine
from app.modules.businesses.models import Business
from app.modules.notifications.models import NotificationOutbox
from app.modules.notifications.service import process_outbox_batch


async def _run_outbox_dispatch_async(limit_per_tenant: int = 25) -> int:
    settings = get_settings()
    init_db_engine(settings)
    factory = get_session_factory()
    total_processed = 0

    async with factory() as session:
        business_ids = (
            await session.scalars(select(Business.id).where(Business.status == "active"))
        ).all()

    for bid in business_ids:
        async with factory() as session:
            async with session.begin():
                if session.get_bind().dialect.name == "postgresql":
                    await session.execute(
                        text("SELECT set_config('app.current_business_id', :bid, true)"),
                        {"bid": str(bid)},
                    )
                total_processed += await process_outbox_batch(session, limit=limit_per_tenant)
    return total_processed


async def _recover_stale_outbox_async(lease_minutes: int = 10) -> int:
    settings = get_settings()
    init_db_engine(settings)
    factory = get_session_factory()
    cutoff = datetime.now(UTC) - timedelta(minutes=lease_minutes)
    recovered = 0

    async with factory() as session:
        business_ids = (await session.scalars(select(Business.id))).all()

    for bid in business_ids:
        async with factory() as session:
            async with session.begin():
                if session.get_bind().dialect.name == "postgresql":
                    await session.execute(
                        text("SELECT set_config('app.current_business_id', :bid, true)"),
                        {"bid": str(bid)},
                    )
                res = await session.execute(
                    update(NotificationOutbox)
                    .where(
                        NotificationOutbox.business_id == bid,
                        NotificationOutbox.status == "processing",
                        NotificationOutbox.updated_at < cutoff,
                    )
                    .values(
                        status="failed",
                        next_attempt_at=datetime.now(UTC),
                        last_error="Recovered stale processing lease after worker interruption.",
                    )
                )
                recovered += int(res.rowcount or 0)
    return recovered


@celery_app.task(name="app.workers.notification_tasks.dispatch_notification_outbox")
def dispatch_notification_outbox(limit_per_tenant: int = 25) -> int:
    """Poll and dispatch due notification outbox items per tenant under RLS."""
    return asyncio.run(_run_outbox_dispatch_async(limit_per_tenant=limit_per_tenant))


@celery_app.task(name="app.workers.notification_tasks.recover_stale_outbox_jobs")
def recover_stale_outbox_jobs(lease_minutes: int = 10) -> int:
    """Recover outbox items stuck in processing state after a worker crash."""
    return asyncio.run(_recover_stale_outbox_async(lease_minutes=lease_minutes))
