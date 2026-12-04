"""Celery tasks for periodic compliance reminder evaluation under tenant RLS."""

import asyncio
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, text

from app.core.celery_app import celery_app
from app.core.config import get_settings
from app.database.session import get_session_factory, init_db_engine
from app.modules.businesses.models import Business
from app.modules.reminders.models import ComplianceReminder


async def _evaluate_due_reminders_async() -> int:
    settings = get_settings()
    init_db_engine(settings)
    factory = get_session_factory()
    due_horizon = datetime.now(UTC).date() + timedelta(days=30)
    count = 0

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
                rows = (
                    await session.scalars(
                        select(ComplianceReminder).where(
                            ComplianceReminder.business_id == bid,
                            ComplianceReminder.status == "pending",
                            ComplianceReminder.due_date <= due_horizon,
                        )
                    )
                ).all()
                count += len(rows)
    return count


@celery_app.task(name="app.workers.compliance_tasks.evaluate_compliance_reminders")
def evaluate_compliance_reminders() -> int:
    """Evaluate pending compliance reminders across active tenants under RLS."""
    return asyncio.run(_evaluate_due_reminders_async())
