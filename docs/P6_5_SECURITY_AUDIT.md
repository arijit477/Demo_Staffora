# Staffora P6.5 — Security Audit, Dependency Scan & Hardening

## 1. Application Security Controls Verified
- **Auth & Sessions**: Argon2id password hashing, JWT access tokens, rotating refresh tokens with reuse detection, CSRF double-submit cookies, and production fail-closed Redis rate limiting (`503` on Redis outage).
- **HTTP Security Headers**: `SecurityHeadersMiddleware` sets `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, `Content-Security-Policy`, and `HSTS` (production).
- **Production Guardrails**: `Settings._validate_production_security` blocks startup if `BOOTSTRAP_ADMIN_SECRET` is set, `JWT_SECRET_KEY` is weak, `REDIS_URL` is missing, `STORAGE_BACKEND=local`, or mock providers are active.

## 2. Dependency & Secret Scan Results
- **Backend (`uv run ruff check .`)**: Passed (0 errors).
- **Frontend (`npm audit --omit=dev`)**: 0 critical, **2 high, 1 moderate** (`react-router` / `react-router-dom` 6.x and `zod` <4.6.6, both requiring major-version breaking upgrades `react-router-dom@7.x` and `zod@4.x`).
  - **Action**: Recorded for scheduled major-version upgrade with regression testing; not force-upgraded automatically per safety policy.
- **Deferred Auth Lifecycle Items**: Self-service email password reset and TOTP MFA remain post-MVP items (requires live SES domain verification first).
