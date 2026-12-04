"""Celery tasks for billing event reconciliation."""

import asyncio

from sqlalchemy import select

from app.core.celery_app import celery_app
from app.core.config import get_settings
from app.database.session import get_session_factory, init_db_engine
from app.modules.billing.models import BillingEvent


async def _count_failed_billing_events_async() -> int:
    init_db_engine(get_settings())
    factory = get_session_factory()
    async with factory() as session:
        rows = (
            await session.scalars(select(BillingEvent.id).where(BillingEvent.status == "failed"))
        ).all()
        return len(rows)


@celery_app.task(name="app.workers.billing_tasks.reconcile_pending_billing_events")
def reconcile_pending_billing_events() -> int:
    """Inspect failed Stripe webhook events for operational alerting."""
    return asyncio.run(_count_failed_billing_events_async())
