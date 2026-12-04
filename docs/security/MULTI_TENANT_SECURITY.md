# Staffora — Multi-Tenant Security & RLS Architecture

**Phase:** Phase 2 SaaS Foundation  
**Implementation:** `backend/app/database/session.py`, `backend/app/api/dependencies.py`, `backend/alembic/versions/20261204_0001_phase2_auth_tenancy_rbac_rls.py`

---

## 1. Tenant Context Lifecycle
1. **Identity Verification**: `get_auth_context` validates the JWT and active `UserSession` in the database, then binds `app.current_user_id` transaction-locally (`set_config('app.current_user_id', :user_id, true)`).
2. **Bootstrap Membership Discovery**: `user_business_memberships` and `businesses` allow `SELECT` when `user_id = app.current_user_id` so authenticated users can discover their own memberships without exposing other tenants' rows (avoiding circular RLS lockouts).
3. **Active Business Verification**: `resolve_verified_tenant_context` checks `UserBusinessMembership` (`status = 'active'`) and `Business.status` in PostgreSQL before binding `app.current_business_id` (`set_config('app.current_business_id', :business_id, true)`).
4. **Automatic Cleanup**: Because `is_local = true` (`SET LOCAL` semantics), PostgreSQL automatically clears both settings when the transaction commits or rolls back—preventing tenant context leakage on Neon PgBouncer pooled connections.

## 2. Fail-Closed PostgreSQL RLS Policies
Implemented in migrations `0001_phase2_foundation` and `0002_harden_rls_policies` (verified live on Neon PostgreSQL 18.7):
- `business_locations`: `ENABLE` + `FORCE ROW LEVEL SECURITY`; `SELECT`/`INSERT`/`UPDATE`/`DELETE` require `business_id = NULLIF(current_setting('app.current_business_id', true), '')::uuid`.
- `user_business_memberships`: `ENABLE` + `FORCE ROW LEVEL SECURITY`; `SELECT` allows `business_id = app.current_business_id` or `user_id = app.current_user_id` (bootstrap discovery); `INSERT` and `UPDATE` strictly require `business_id = app.current_business_id` (preventing a user from inserting their own membership into an unrelated business).
- `businesses`: `ENABLE` + `FORCE ROW LEVEL SECURITY`; `SELECT` scoped to active `app.current_business_id` or active membership for `app.current_user_id`; `INSERT` requires `app.current_user_id IS NOT NULL`; `UPDATE` requires `id = app.current_business_id`.
- `audit_logs`: `ENABLE` + `FORCE ROW LEVEL SECURITY`; `SELECT` scoped to `business_id = app.current_business_id` or `(business_id IS NULL AND actor_user_id = app.current_user_id)`; `INSERT` scoped to `business_id = app.current_business_id` or `(business_id IS NULL AND (actor_user_id = app.current_user_id OR actor_user_id IS NULL))`.

## 3. Role Separation & Super Admin Boundary
- **Migration Role (`staffora_migrator`)**: Owns tables and runs Alembic DDL via Neon's direct endpoint.
- **Application Role (`staffora_app`)**: `NOSUPERUSER NOBYPASSRLS`; cannot bypass RLS policies.
- **Super Admin Boundary**: No hidden `OR is_platform_admin` bypass policy exists on tenant tables.
