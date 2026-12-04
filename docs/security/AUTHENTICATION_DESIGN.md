# Staffora — Authentication Design

**Phase:** Phase 2 SaaS Foundation  
**Implementation:** `backend/app/core/security.py`, `backend/app/modules/auth/`, `backend/app/api/dependencies.py`

---

## 1. Password Hashing & Validation
- **Algorithm**: **Argon2id** via `argon2-cffi` (`argon2.PasswordHasher`).
- **Password Policy**: Minimum 10 characters, requiring uppercase, lowercase, numeric, and special characters.
- **Storage & Exposure**: Plaintext passwords are never stored or logged; `password_hash` is never returned in any API schema.

## 2. Token Lifecycle
- **Access Token (JWT)**:
  - Short-lived (default `15` minutes, `ACCESS_TOKEN_EXPIRE_MINUTES`).
  - Signed with `HS256` using `JWT_SECRET_KEY` (production startup rejects placeholder/short secrets).
  - Claims: `sub` (user UUID), `sid` (session UUID), `iss` (`staffora`), `iat`, `exp`, `jti`, `typ: "access"`, and optional `bid` (verified active `business_id`). Contains zero employee PII.
- **Refresh Token (Opaque + Rotated)**:
  - Longer-lived (default `7` days, `REFRESH_TOKEN_EXPIRE_DAYS`).
  - Cryptographically random (`secrets.token_urlsafe(48)`), stored in `refresh_tokens` strictly as a **SHA-256 hex digest** (`token_hash`).
  - **Rotation & Reuse Detection**: Every `POST /api/v1/auth/refresh` marks the presented token `used_at = now()` and issues a new token in the same `token_family_id`. If an already-used or revoked token is presented, the entire `token_family_id` and its `UserSession` are immediately revoked and committed, and an `auth.refresh_reuse_detected` audit event is recorded.

## 3. Cookies, CSRF & Local Development Differences
- **Browser Auth**: Uses `HttpOnly` cookies (`staffora_access` on `/`, `staffora_refresh` on `/api/v1/auth`) so JavaScript cannot read auth tokens (`localStorage` is never used).
- **CSRF Protection**: Double-submit cookie (`staffora_csrf`, `httponly=False`) paired with `X-CSRF-Token` header on state-changing cookie-authenticated requests (`POST`, `PATCH`, `DELETE`).
- **Local Development vs. Production**:
  - Local HTTP dev: `COOKIE_SECURE=false`, `COOKIE_SAMESITE=lax`.
  - Production HTTPS: `COOKIE_SECURE=true`, `COOKIE_SAMESITE=lax`, strong `JWT_SECRET_KEY` (>= 32 chars).

## 4. Redis-Backed Atomic Rate Limiting
- Implemented in `backend/app/core/rate_limit.py` (`RedisRateLimiter`).
- Uses an atomic Redis Lua script (`INCR` + `PEXPIRE` on first increment) so rate-limit counters are shared across all application workers without race conditions.
- Separate limits for login (`LOGIN_RATE_LIMIT_MAX_REQUESTS=10` per `60s`) and registration (`REGISTER_RATE_LIMIT_MAX_REQUESTS=5` per `60s`).
- **Safe Failure & Local Dev**: When `REDIS_URL` is configured and Redis is unreachable, the limiter logs a warning without credentials/PII and fails open safely. When `REDIS_URL` is unconfigured in local dev/tests, it falls back to a local sliding-window counter.

## 5. Dev-Only Super Admin Bootstrap
- Public registration (`POST /api/v1/auth/register`) always sets `is_platform_admin=False`.
- Development Super Admin creation uses `backend/scripts/bootstrap_super_admin.py`, which is disabled when `APP_ENV=production`, requires `BOOTSTRAP_ADMIN_SECRET`, and prompts interactively for a strong password.
