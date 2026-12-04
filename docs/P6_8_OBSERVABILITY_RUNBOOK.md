# Staffora P6.8 — Observability, Monitoring & Alerting Runbook

## 1. Structured Logging & Privacy
- `RequestIDMiddleware` attaches `request_id` to every response and structured JSON log (`timestamp`, `level`, `request_id`, `method`, `path`, `status_code`, `duration_ms`).
- Passwords, JWTs, refresh tokens, payment secrets, passport/RTW documents, and presigned URLs are never logged.

## 2. Health, Readiness & Metrics Endpoints
- `GET /api/v1/health` and `GET /api/v1/health/live`: process liveness (`200 OK`).
- `GET /api/v1/health/ready`: checks Neon PostgreSQL (`SELECT 1`) and Redis (`PING`), returning `503` when degraded.
- `GET /api/v1/metrics`: low-cardinality operational counters (`http_requests_total`, `http_errors_5xx_total`, `auth_failures_total`, `rate_limit_blocked_total`, `outbox_dispatched_total`, `outbox_permanent_failures_total`, `webhook_failures_total`).

## 3. Recommended CloudWatch Alarms (Staging/Production)
- 5xx error rate > 2% over 5 minutes; `/health/ready` != `200` for 2 consecutive checks; `notification_outbox` `permanently_failed` count > 0; Stripe webhook failures > 3 in 15 minutes.
