# Staffora P6.1 — Repository Audit & Technical Debt Register

| Area | Finding | Severity | Affected Files | Phase 6 Resolution |
| :--- | :--- | :--- | :--- | :--- |
| Rate Limiting | Production auth rate limiting fails open unconditionally if Redis is down | High | `backend/app/core/rate_limit.py` | Add `rate_limit_fail_closed_in_production` policy (`503 ServiceUnavailable`) when `app_env == "production"`. |
| Background Workers | No Celery app/worker/beat; outbox only runs when called directly | High | `backend/pyproject.toml`, `docker-compose.yml` | Install `celery`, add `app/core/celery_app.py` and `app/workers/*` with `FOR UPDATE SKIP LOCKED` + lease recovery. |
| Document Storage | Only `LocalPrivateStorage` exists; no S3 adapter or presigned URL support | High | `backend/app/modules/documents/storage.py` | Add `S3PrivateStorage` (`boto3`) with opaque keys, server-side encryption, and presigned URLs. |
| Config Safety | Production mode allows mock providers/local storage/bootstrap secret | Critical | `backend/app/core/config.py` | Enforce strict production validation in `Settings._validate_production_security`. |
| Security Headers | Missing `CSP`, `X-Content-Type-Options`, `Referrer-Policy`, `HSTS` | Medium | `backend/app/main.py` | Add `SecurityHeadersMiddleware`. |
| Health & Metrics | `/health/live` alias missing (`mds/P6.md` P6.8); no metrics endpoint | Medium | `backend/app/api/v1/health.py` | Add `/health/live` alias, `/metrics` summary, and outbox backlog check. |
| Docker Security | `backend.Dockerfile` runs as `root` without `.dockerignore` | Medium | `infrastructure/docker/backend.Dockerfile` | Add non-root `staffora` user, healthcheck, and `.dockerignore`. |
| Password Reset / MFA | Self-service email password reset & TOTP MFA deferred from MVP | Low (Deferred) | `backend/app/modules/auth/` | Documented as launch-readiness item in `P6_5_SECURITY_AUDIT.md`. |
