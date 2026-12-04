# Staffora Phase 6 — Implementation Plan & Baseline Assessment

## 1. Current Architecture Assessment
- **Backend**: Modular monolith (`FastAPI` + `SQLAlchemy 2` async + `Pydantic v2` + `Alembic` + `Neon PostgreSQL` with `staffora_app` `NOBYPASSRLS` role).
- **Frontend**: Feature-based `React 18` + `TypeScript` (`strict: true`) + `Vite` + `Tailwind CSS` + `TanStack Query` + `Zustand`.
- **Phase 5 Baseline (Re-verified)**:
  - Backend: `31 passed, 0 failed, 0 skipped` (`uv run pytest -v`), `ruff check .` passed.
  - Frontend: `tsc --noEmit` passed, `eslint .` passed, `vitest run` `13 passed` (`4 test files`), `vite build` succeeded.
  - Alembic head: `0005_phase5_billing` applied on Neon PostgreSQL.

## 2. Technical Debt, Security Risks & Integration Gaps
1. **Redis & Celery (P6.2)**: `celery` is not installed and no worker/beat service exists in `docker-compose.yml`; `rate_limiter` fails open when `REDIS_URL` is unset or Redis errors, which is unsafe for production auth endpoints.
2. **Private Document Storage (P6.3)**: Only `LocalPrivateStorage` exists (`documents/storage.py`); `S3PrivateStorage` with `boto3` and short-lived presigned URLs is missing.
3. **Production Config Validation (P6.4)**: `Settings._validate_production_security` validates `JWT_SECRET_KEY`, but does not block production startup if `STRIPE_SECRET_KEY`, `EMAIL_PROVIDER=mock/logging`, `SMS_PROVIDER=mock/logging`, `STORAGE_BACKEND=local`, `BOOTSTRAP_ADMIN_SECRET`, or `REDIS_URL` are left in dev/mock defaults.
4. **Security Headers & Observability (P6.5, P6.8)**: Missing response security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, `CSP`, `HSTS`), `/health/live` alias, and Prometheus/CloudWatch-ready in-process metrics.
5. **E2E & Load Testing (P6.6–P6.7)**: No Playwright E2E suite or load-test harness exists yet.
6. **Docker, CI/CD & DR (P6.10–P6.11)**: `backend.Dockerfile` runs as root; no `.dockerignore`, no `celery` worker/beat in `docker-compose.yml`, no GitHub Actions CI/CD workflow, and no backup/rollback/GDPR/handover runbooks.

## 3. Execution Sequence & Acceptance Criteria
- Execute P6.1 -> P6.2 -> P6.3 -> P6.4 -> P6.5 -> P6.6 -> P6.7 -> P6.8 -> P6.9 -> P6.10 -> P6.11 -> P6.12 sequentially.
- Host environment constraints: `docker` CLI and local `redis-server` are not installed on this Windows host; live AWS/Stripe/SES/Twilio credentials are not provisioned. All live external verifications are explicitly marked `BLOCKED` while unit, mock, and live Neon PostgreSQL RLS tests are executed and recorded truthfully.
