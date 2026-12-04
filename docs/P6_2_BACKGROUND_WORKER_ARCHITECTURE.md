# Staffora P6.2 — Redis & Celery Background Worker Architecture

## 1. Redis Infrastructure
- Configured in `backend/app/core/rate_limit.py` with connection pooling (`max_connections=20`), `retry_on_timeout=True`, and `socket_timeout=1.0`.
- **Production Fail-Closed Policy**: When `APP_ENV=production` and `RATE_LIMIT_FAIL_CLOSED_IN_PRODUCTION=true`, Redis unavailability raises `503 RateLimiterUnavailableError` rather than allowing unlimited auth attempts.

## 2. Celery Architecture & Queues
- Configured in `backend/app/core/celery_app.py` with dedicated queues: `notifications`, `compliance`, `billing`, `maintenance`.
- Reliability flags: `task_acks_late=True`, `worker_prefetch_multiplier=1`, `task_reject_on_worker_lost=True`.
- Beat schedule (`docker-compose.yml` `celery-beat`): `dispatch_notification_outbox` (60s), `recover_stale_outbox_jobs` (300s), `cleanup_expired_sessions` (3600s).
- **Worker Tenant Isolation**: Workers discover active `business_id` values and open per-tenant transactions applying `SELECT set_config('app.current_business_id', :bid, true)` without `BYPASSRLS`.
- **Verification Status**: Unit-tested (`test_celery_app_queues_and_reliability_settings`, `test_production_rate_limiter_fails_closed_on_redis_outage`). Live multi-container Redis + Celery worker execution is **BLOCKED** on this host (no local Docker/Redis daemon).
