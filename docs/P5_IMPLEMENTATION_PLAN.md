# Staffora Phase 5 — Implementation Plan & Pre-Work Assessment

## 1. Stage 0 Repository Audit Findings
1. **Background Jobs & Redis**:
   - `backend/pyproject.toml` includes `redis>=5.2.0` (used by `app/core/rate_limit.py`), but **Celery is not installed** and no worker service exists in the repo.
   - Local development has no running Redis instance (`REDIS_URL` unset).
   - **Decision**: Implement a **transactional outbox (`notification_outbox`) + async background dispatcher/retry service** with exponential backoff, max retry limits, dead-letter (`permanently_failed`) handling, and `idempotency_key` deduplication—avoiding unnecessary Celery/broker infrastructure while remaining worker-compatible.
2. **External Provider SDKs**:
   - `stripe`, `boto3`, and `twilio` are not installed. Promoting `httpx` to main dependencies in `backend/pyproject.toml` enables async REST integration with Stripe, Amazon SES (SigV4), and Twilio, plus HMAC-SHA256 (`Stripe-Signature`) and HMAC-SHA1 (`X-Twilio-Signature`) verification using Python stdlib (`hmac`, `hashlib`), with mock/logging providers for tests and unconfigured dev.
3. **Commercial Pricing**:
   - `docs/requirements/PRD.md` contains no approved commercial pricing.
   - **Decision**: Seed configurable **development/test** plans (`is_test_plan=True`) with placeholder test prices and Stripe test price references. Production pricing and live Stripe price IDs require explicit business approval.

## 2. Staged Implementation Plan
- **Stage 1 — Billing Foundation**:
  - RBAC permissions (`billing.read`, `billing.manage`).
  - Billing models, Alembic migration `20261204_0005_phase5_billing_notifications.py` with RLS, Stripe provider abstraction, customer reuse/idempotency, Checkout & Portal sessions, signature-verified idempotent webhook handler (with out-of-order protection), and centralized entitlement enforcement (`EntitlementService`).
- **Stage 2 — Notification Foundation**:
  - RBAC permissions (`notification.read`, `notification.manage`, `notification.preferences.update`).
  - Notification models, preferences (including permanent SMS opt-out guard), templates with HTML escaping, in-app notification centre APIs, and transactional outbox.
- **Stage 3 — Email (SES) & SMS (Twilio) Providers**:
  - Async `EmailProvider` (SES / Mock / Logging) and `SmsProvider` (Twilio / Mock / Logging), delivery tracking (`notification_deliveries`), Twilio callback signature validation, and retry/dead-letter dispatcher.
- **Stage 4 — Event Integration & Frontend**:
  - Connect HR compliance reminders, shift scheduling, leave approvals, and billing events to the centralized notification event publisher.
  - Build Billing & Subscription pages, Notification Bell + Centre, and Notification Preferences UI.
- **Stage 5 — QA & Reporting**:
  - Backend billing/webhook/notification/callback/integration tests, live Neon PostgreSQL RLS tests, frontend Vitest tests, `ruff`, `tsc`, `eslint`, `vite build`, documentation, and `docs/P5_FINAL_REPORT.md`.
