# STAFFORA — PHASE 2.1 SECURITY VERIFICATION & CLOSURE

## Objective

Complete the outstanding database security validation and infrastructure improvements from Phase 2.

This is a remediation and verification task, not a new feature-development phase.

Do not implement Phase 3 features.

## 1. Inspect the existing implementation

Read:

- `docs/P2_FINAL_REPORT.md`
- `docs/security/MULTI_TENANT_SECURITY.md`
- `docs/security/AUTHENTICATION_DESIGN.md`
- `docs/security/RBAC_PERMISSION_MATRIX.md`
- Existing Alembic migration files.
- `backend/tests/test_rls_postgres.py`
- Existing database configuration.
- Existing Redis configuration and rate limiter.

Do not recreate working components.

## 2. Configure a PostgreSQL test environment

Use either:

- A dedicated local PostgreSQL instance, or
- A dedicated Neon development branch.

Never use the production database.

Configure `TEST_DATABASE_URL` using a private environment variable.

Do not commit credentials or expose connection strings in reports.

Ensure the test database uses the normal application database role for RLS tests, not a superuser, table owner or `BYPASSRLS` role.

Verify that the migration role and application role have appropriately separated privileges.

## 3. Execute and verify Alembic migrations

Run:

`uv run alembic upgrade head`

Verify:

- All migration operations succeed.
- Tables and constraints are created.
- Foreign keys are valid.
- Indexes are present.
- RLS is enabled.
- FORCE ROW LEVEL SECURITY is applied where intended.
- Policies exist and are attached to the correct tables.
- The normal application role cannot bypass RLS.

Inspect migration downgrade logic. Do not run destructive downgrade operations against production.

If migration errors occur, investigate and correct them without resetting existing project data.

## 4. Audit RLS policy security

Review the actual SQL policies, not only their documentation.

Pay particular attention to:

- Business membership discovery.
- Business creation.
- Membership insertion.
- Membership role updates.
- Business context switching.
- Audit log insertion.
- Cross-tenant relationship integrity.

Verify that a user cannot create their own membership in an unrelated business through direct database operations.

Verify that business ownership is established only through the authorized onboarding flow.

Check that the policies do not accidentally grant access through overly broad OR conditions.

Ensure that RLS policy expressions cannot be abused to escalate privileges.

Verify transaction-local tenant context using `set_config(..., true)` and confirm no context leakage occurs when pooled connections are reused.

Test missing tenant context and missing user context.

## 5. Execute PostgreSQL RLS integration tests

Use at least:

- Business A
- Business B
- User A
- User B
- A user belonging to both businesses with different roles.

Test:

1. Business A cannot read Business B records.
2. Business A cannot update Business B records.
3. Business A cannot delete Business B records.
4. User A cannot insert records into Business B.
5. Unauthorized membership creation is rejected.
6. Users cannot modify their own roles through direct application operations.
7. Missing tenant context returns no tenant-owned data.
8. Switching business requires active membership.
9. Context does not leak between consecutive transactions.
10. RLS is enforced when queries run through the normal application role.

Run the actual PostgreSQL test suite.

Do not replace these tests with SQLite or mocked tests.

## 6. Replace the in-memory rate limiter

Replace `InMemoryRateLimiter` with a Redis-backed implementation.

Requirements:

- Shared rate-limit state across application workers.
- Atomic counter operations.
- Appropriate expiry windows.
- Separate login and registration limits.
- Safe Redis failure behavior.
- No exposure of passwords, tokens or secrets in logs.

Use an atomic Redis operation or Lua script to prevent race conditions.

Document the development and production configuration.

Add tests for the rate limiter.

## 7. Security regression tests

Re-run:

- Authentication tests.
- Refresh-token reuse tests.
- Logout and session revocation tests.
- Business onboarding tests.
- RBAC tests.
- Cross-tenant access tests.
- Frontend tests.
- Backend lint.
- Frontend type checking and production build.

Do not claim any test passed unless it was actually executed.

## 8. Update documentation

Update:

- `docs/security/MULTI_TENANT_SECURITY.md`
- `docs/security/AUTHENTICATION_DESIGN.md`
- `docs/P2_FINAL_REPORT.md`

Add:

`docs/P2_SECURITY_VERIFICATION_REPORT.md`

Include:

- PostgreSQL environment used.
- Migration execution evidence.
- Application and migration database roles.
- RLS policy audit results.
- Cross-tenant test results.
- Redis rate-limiter implementation.
- Regression test results.
- Remaining risks.

Do not include passwords, secrets or full database connection strings.

## 9. Definition of done

Phase 2 security closure requires:

1. Alembic migration executes successfully against PostgreSQL.
2. RLS policies are actually enabled and verified.
3. Cross-tenant tests pass using the normal application role.
4. Missing tenant context fails closed.
5. No tenant context leaks across pooled transactions.
6. Unauthorized membership creation is prevented.
7. Redis-backed rate limiting works.
8. Existing authentication and RBAC tests still pass.
9. Documentation is updated.
10. A security verification report is generated.

If any critical test fails, fix it before reporting completion.

Do not begin Phase 3.

Stop and wait for human review.