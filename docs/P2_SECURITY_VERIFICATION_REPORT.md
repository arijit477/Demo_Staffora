# Staffora — Phase 2.1 Security Verification & Closure Report

**Phase:** Phase 2.1 — Security Verification & Closure  
**Date:** 2026-12-04  
**Status:** Complete (all Phase 2.1 closure gates passed; awaiting human review before Phase 3)

---

## 1. PostgreSQL Environment Used
- **Provider**: Neon Serverless PostgreSQL (`PostgreSQL 18.7`, development branch configured via private `DATABASE_URL` in `backend/.env`; no credentials or connection strings are stored in this report).
- **URL Normalization**: Added `prepare_asyncpg_url()` in `backend/app/database/session.py` so standard Neon `postgresql://...?sslmode=require&channel_binding=require` URLs normalize cleanly to `postgresql+asyncpg://` with `ssl="require"` and `statement_cache_size=0` for PgBouncer transaction pooling.

---

## 2. Migration Execution Evidence
Executed `uv run alembic upgrade head` against the Neon development database:
- `0001_phase2_foundation`: Created `users`, `roles`, `permissions`, `role_permissions`, `businesses`, `business_locations`, `user_business_memberships`, `user_sessions`, `refresh_tokens`, and `audit_logs`; seeded 4 roles and 10 permissions; enabled and forced RLS on tenant-scoped tables. *(Fixed `asyncpg` single-statement execution requirement in `_apply_rls_policies()`.)*
- `0002_harden_rls_policies`: Tightened `rls_memberships_insert` and `rls_audit_logs_insert` policies.
- Verified via `pg_class` and `pg_policies` inspection on Neon: `audit_logs`, `business_locations`, `businesses`, and `user_business_memberships` all have `relrowsecurity = true` and `relforcerowsecurity = true`.

---

## 3. Application & Migration Database Roles
- **Migration Role**: `neondb_owner` (`rolsuper = false`, `rolbypassrls = true`, `rolcreaterole = true`). Used exclusively for Alembic DDL migrations.
- **Application Role**: `staffora_app` (`NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS`). Granted `SELECT, INSERT, UPDATE, DELETE` on operational tables, `SELECT` on RBAC reference tables, and `SELECT, INSERT` only (`REVOKE UPDATE, DELETE`) on `audit_logs`. Verified at runtime via `SELECT current_user, rolbypassrls, rolsuper` (`staffora_app`, `False`, `False`).

---

## 4. RLS Policy Audit Results & Remediation
Auditing the SQL policies uncovered and resolved two critical issues:
1. **Overly Broad `user_business_memberships` INSERT Policy**: `0001` originally allowed `OR user_id = app.current_user_id` on `INSERT`, which could allow a user to insert their own membership into an unrelated business via direct SQL. **Fixed** in `0002_harden_rls_policies` so `rls_memberships_insert` strictly enforces `WITH CHECK (business_id = app.current_business_id)`.
2. **`audit_logs` INSERT Policy & Login Context**:
   - **Fixed** in `0002_harden_rls_policies` so non-tenant logs (`business_id IS NULL`) cannot spoof another `actor_user_id`.
   - **Fixed** in `login_user` (`backend/app/modules/auth/service.py`) to call `set_rls_tenant_context(db, default_business_id)` before recording `auth.login.succeeded` when a single-business user's session defaults to their active business (caught by live Neon RLS testing).

---

## 5. Cross-Tenant PostgreSQL Test Results
Executed `backend/tests/test_rls_postgres.py` against Neon PostgreSQL 18.7 under `staffora_app` (`NOBYPASSRLS`) with `pool_size=1, max_overflow=0` to force connection reuse:
1. Business A cannot read Business B `business_locations` (`visible_locs == [loc_a_id]`) — **PASS**.
2. Business A cannot update Business B records (`rowcount == 0`) — **PASS**.
3. Business A cannot delete Business B records (`rowcount == 0`) — **PASS**.
4. User A cannot insert `business_locations` into Business B (`InsufficientPrivilegeError`) — **PASS**.
5. User A cannot insert own membership into Business B (`InsufficientPrivilegeError`) — **PASS**.
6. User A cannot modify own membership role via API (`403 Forbidden`) — **PASS**.
7. Missing tenant context returns 0 rows in `business_locations` — **PASS**.
8. Switching to Business B without active membership returns `403 Forbidden` — **PASS**.
9. Consecutive transactions on the same pooled connection (`pool_size=1`) retain zero `app.current_business_id` context — **PASS**.
10. All queries executed as `staffora_app` (`rolbypassrls = false`) — **PASS**.

---

## 6. Redis-Backed Atomic Rate Limiter
- Replaced `InMemoryRateLimiter` with `RedisRateLimiter` in `backend/app/core/rate_limit.py`.
- Uses an atomic Redis Lua script (`INCR` + `PEXPIRE` on first hit) to share rate-limit state across workers without race conditions.
- Configured separate limits for login (`LOGIN_RATE_LIMIT_MAX_REQUESTS=10` per `60s`) and registration (`REGISTER_RATE_LIMIT_MAX_REQUESTS=5` per `60s`).
- **Safe Failure Behavior**: If `REDIS_URL` is configured and Redis raises `RedisError`, logs a warning without credentials/PII and fails open; if `REDIS_URL` is unconfigured in local dev/tests, uses a local sliding-window fallback.
- Verified with unit tests in `backend/tests/test_rate_limit.py` (2 passed).

---

## 7. Regression Test Results

| Check | Command | Result |
| :--- | :--- | :--- |
| Backend full suite (incl. Neon RLS & Redis rate limiter) | `uv run pytest -v` | **19 passed** (`test_auth.py` 6, `test_businesses.py` 3, `test_foundation.py` 4, `test_health.py` 2, `test_rate_limit.py` 2, `test_rbac.py` 1, `test_rls_postgres.py` 1) |
| Backend lint | `uv run ruff check .` | **All checks passed!** |
| Frontend typecheck | `npm run typecheck` | **Passed** (`0` errors) |
| Frontend lint | `npm run lint` | **Passed** (`0` errors) |
| Frontend unit/component tests | `npm run test` (`vitest run`) | **4 passed** (`src/test/authAndBusiness.test.tsx`) |
| Frontend production build | `npm run build` | **Passed** (`dist/` built cleanly) |

---

## 8. Remaining Risks
1. **Live Redis Instance**: `REDIS_URL` is currently unset in local `.env` (Docker/Redis is not installed on this host), so Redis Lua execution was verified with an async Redis mock rather than a live Redis server.
2. **Production Role Provisioning**: Production deployment must provision `staffora_app` (`NOBYPASSRLS`) with its own secret credentials separate from `staffora_migrator`.
