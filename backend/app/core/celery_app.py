"""Celery application configuration for Staffora background workers."""

from celery import Celery

from app.core.config import get_settings


def create_celery_app() -> Celery:
    """Create and configure the Celery instance with dedicated queues and beat schedule."""
    settings = get_settings()
    broker = settings.celery_broker_url or settings.redis_url or "memory://"
    backend = settings.celery_result_backend or settings.redis_url or "cache+memory://"

    app = Celery(
        "staffora",
        broker=broker,
        backend=backend,
        include=[
            "app.workers.notification_tasks",
            "app.workers.compliance_tasks",
            "app.workers.billing_tasks",
            "app.workers.maintenance_tasks",
        ],
    )
    app.conf.update(
        task_default_queue="maintenance",
        task_routes={
            "app.workers.notification_tasks.*": {"queue": "notifications"},
            "app.workers.compliance_tasks.*": {"queue": "compliance"},
            "app.workers.billing_tasks.*": {"queue": "billing"},
            "app.workers.maintenance_tasks.*": {"queue": "maintenance"},
        },
        task_acks_late=True,
        worker_prefetch_multiplier=1,
        task_reject_on_worker_lost=True,
        task_serializer="json",
        result_serializer="json",
        accept_content=["json"],
        timezone="UTC",
        enable_utc=True,
        task_always_eager=settings.celery_task_always_eager,
        beat_schedule={
            "dispatch-notification-outbox": {
                "task": "app.workers.notification_tasks.dispatch_notification_outbox",
                "schedule": 60.0,
            },
            "recover-stale-outbox-jobs": {
                "task": "app.workers.notification_tasks.recover_stale_outbox_jobs",
                "schedule": 300.0,
            },
            "cleanup-expired-sessions": {
                "task": "app.workers.maintenance_tasks.cleanup_expired_sessions",
                "schedule": 3600.0,
            },
        },
    )
    return app


celery_app = create_celery_app()
