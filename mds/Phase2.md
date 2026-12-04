# STAFFORA — PHASE 2 IMPLEMENTATION
## SaaS Foundation: Authentication, Business Onboarding, Multi-Tenancy and RBAC

**Project:** Staffora  
**Phase:** Phase 2  
**Estimated duration:** 2 weeks  
**Architecture:** Modular Monolith  
**Execution:** Inspect → Plan → Implement → Test → Report  
**Development environment:** Windows 11, VS Code, Claude Code / Antigravity

---

# 1. YOUR ROLE

Act as a Senior SaaS Architect, Backend Security Engineer, Full-Stack Developer and PostgreSQL Database Engineer.

You are continuing the existing Staffora project.

Staffora is a multi-tenant HR and employee compliance SaaS platform targeting UK small and medium-sized businesses.

Phase 1 established the architecture, database design and application scaffolding.

Your task is to implement the SaaS foundation so that users can securely register, authenticate, create businesses, join businesses and access functionality according to their permissions.

This is the security foundation of the entire application.

Prioritize security, tenant isolation and maintainability over development speed.

Do not implement HR or employee management functionality yet.

# 2. MANDATORY PRE-IMPLEMENTATION AUDIT

Before writing code, inspect:

- `AGENTS.md`
- `README.md`
- `docs/architecture/SYSTEM_ARCHITECTURE.md`
- `docs/architecture/UI_UX_SPECIFICATION.md`
- `docs/requirements/PRD.md`
- `docs/database/DATABASE_DESIGN.md`
- `docs/database/STAFFORA_ERD.md`
- `docs/P1_FINAL_REPORT.md`
- Existing backend and frontend source code.
- Existing database configuration.
- Existing Docker configuration.
- Existing tests and migrations.

If a Phase 1 file has a different name or location, locate the corresponding document.

Verify:

1. Backend starts successfully.
2. Frontend builds successfully.
3. Database architecture is documented.
4. Tenant ownership is defined.
5. The RLS strategy is understood.
6. Existing models and configurations are understood.

If Phase 1 has not been completed or its database design is inconsistent, do not silently invent a replacement. Report the blocking issues and request clarification.

Do not recreate the project.

Extend the existing codebase.

# 3. APPROVED TECHNOLOGY STACK

Maintain the approved stack.

### Frontend
- React
- TypeScript
- Vite
- Tailwind CSS
- shadcn/ui
- React Router
- TanStack Query
- Zustand where necessary
- React Hook Form
- Zod

### Backend
- Python
- FastAPI
- SQLAlchemy 2.0
- Pydantic
- Alembic
- Pytest
- uv

### Database
- Neon Serverless PostgreSQL
- PostgreSQL RLS

### Infrastructure
- Docker
- Docker Compose
- Redis

Do not introduce microservices.

Do not replace existing technologies without documenting a strong technical reason.

# 4. TASK A — AUTHENTICATION SYSTEM

Implement a secure authentication foundation.

## A1. User registration

Implement:

`POST /api/v1/auth/register`

Requirements:

- Full name.
- Email address.
- Password.
- Password confirmation handled by frontend validation.
- Email normalization.
- Duplicate email prevention.
- Strong password validation.
- Secure password hashing.

Use Argon2id for password hashing through a maintained library.

Never store plaintext passwords.

Never return password hashes through API responses.

Registration must create the user in a safe database transaction.

Do not allow public registration as a Super Admin.

## A2. Login

Implement:

`POST /api/v1/auth/login`

Requirements:

- Email and password authentication.
- Generic invalid-credential errors.
- Access token generation.
- Refresh token generation.
- Session creation.
- Account status validation.
- Rate limiting or a documented integration-ready rate-limiting mechanism.

Do not disclose whether an email address exists.

## A3. Token architecture

Use a secure access-token and refresh-token architecture.

Access tokens:
- Short-lived.
- Signed with a configurable secret or private key.
- Include user identifier.
- Include issuer and expiry.
- Include token identifier where appropriate.
- Do not contain sensitive employee information.

Refresh tokens:
- Longer-lived.
- Rotated on refresh.
- Stored securely as hashes in the database.
- Revocable.
- Associated with a session.
- Protected against token reuse.

Do not store refresh tokens in plaintext in the database.

Do not store authentication tokens in browser localStorage.

Prefer secure, HttpOnly cookies for browser authentication.

Configure:
- Secure cookie flag in production.
- Appropriate SameSite policy.
- Cookie path and expiry.
- CSRF protection for cookie-authenticated state-changing requests.

For local development, document the secure configuration differences.

## A4. Refresh endpoint

Implement:

`POST /api/v1/auth/refresh`

Requirements:

- Validate refresh token.
- Verify session.
- Rotate refresh token.
- Revoke the previous refresh token.
- Detect refresh-token reuse.
- Revoke the affected token family/session when reuse is detected.

Ensure refresh operations are transaction-safe.

## A5. Logout

Implement:

`POST /api/v1/auth/logout`

Requirements:

- Revoke the current session.
- Invalidate refresh-token usage.
- Clear authentication cookies.
- Return a consistent response.

Implement:

`POST /api/v1/auth/logout-all`

This should revoke all active sessions for the authenticated user.

## A6. Current user

Implement:

`GET /api/v1/auth/me`

Return only safe user information:

- User ID.
- Full name.
- Email.
- Account status.
- Available business memberships.
- Relevant role information.

Never return password hashes, refresh-token hashes or private security metadata.

## A7. Authentication data model

Inspect the Phase 1 database design.

Add or adapt tables for:

- Users.
- User sessions.
- Refresh-token records, if required by the chosen design.
- Authentication-related audit events.

Avoid creating duplicate tables if the existing schema already covers these requirements.

Use UUIDs and timezone-aware timestamps.

# 5. TASK B — BUSINESS ONBOARDING

A business is a tenant in Staffora.

Implement the initial onboarding flow.

## B1. Business creation

Implement:

`POST /api/v1/businesses`

Authenticated users should be able to create a new business.

Collect:

- Business name.
- Business type.
- Business email.
- Contact number, where supplied.
- Address.
- Postcode.
- Country.
- Timezone.

For the initial UK MVP, default the country to GB where appropriate, but keep the design extensible.

Validate and normalize input.

## B2. Owner membership

When a user creates a business:

1. Create the business.
2. Create a membership for the authenticated user.
3. Assign the Business Admin / Owner role.
4. Commit the operation transactionally.

If any step fails, the entire operation must roll back.

A business must never exist without its intended owner membership due to a partial transaction.

## B3. Business membership

Implement:

`GET /api/v1/businesses`

Return only businesses in which the authenticated user has an active membership.

Implement:

`GET /api/v1/businesses/{business_id}`

Return business details only after verifying the authenticated user's membership and permissions.

Implement:

`PATCH /api/v1/businesses/{business_id}`

Allow only appropriately authorized business administrators to update permitted business details.

Do not allow users to modify their own role or assign themselves elevated permissions through this endpoint.

## B4. Multiple business memberships

Support users who belong to more than one business.

A user may have:

- Business A — Business Admin.
- Business B — Manager.
- Business C — Employee.

Membership roles must be scoped to individual businesses.

The user's role in one business must never grant permissions in another.

## B5. Business context

Implement:

`POST /api/v1/businesses/{business_id}/switch`

This establishes the active business context for the user's application session or request flow.

The backend must independently verify membership before accepting the requested business.

Never trust a frontend-supplied business ID without authorization checks.

Return the active business and the user's membership role.

# 6. TASK C — MULTI-TENANT SECURITY AND RLS

This is the most critical task in Phase 2.

Implement the approved shared PostgreSQL multi-tenant architecture.

Do not rely only on application-level filtering.

## C1. Tenant context

Use the approved tenant context:

`app.current_business_id`

Where necessary, also use:

`app.current_user_id`

The authenticated user's identity must originate from validated server-side authentication, never from an arbitrary request header.

The active business must be verified through an active membership.

## C2. Transaction-scoped PostgreSQL context

Use transaction-local PostgreSQL settings.

For example, use parameterized `set_config` with transaction-local behavior.

Do not use persistent session-level tenant settings.

Ensure:

- Context is set inside the active transaction.
- Context is cleared automatically when the transaction completes.
- Connections returned to the pool cannot retain tenant context.
- Background jobs establish their own verified tenant context.
- Missing tenant context fails closed.

Document how this behaves with Neon pooled connections.

## C3. RLS policies

Implement actual PostgreSQL RLS policies for tenant-owned tables.

At minimum, cover the tenant-owned tables created in Phase 2:

- Businesses, where appropriate.
- Business memberships.
- Business locations, if tenant-owned.
- Any other newly introduced tenant-owned records.

For each tenant-owned table:

- Enable RLS.
- Use FORCE ROW LEVEL SECURITY where appropriate.
- Define SELECT policy.
- Define INSERT policy.
- Define UPDATE policy.
- Define DELETE policy only when deletion is permitted.

Use both `USING` and `WITH CHECK` where appropriate.

Prevent a user from inserting a record for a different business by manipulating `business_id`.

Do not give the normal application database role BYPASSRLS.

The application database role must not own protected tables.

Use separate migration and application database roles with documented privileges.

Do not create a hidden unrestricted Super Admin bypass policy.

## C4. Membership verification

Ensure users can discover their own memberships without exposing other tenants' membership records.

Design the bootstrap membership lookup carefully.

Use the verified authenticated user context to retrieve memberships.

Only after membership validation should the backend establish the active business context.

Avoid circular authorization logic where RLS prevents the application from verifying the membership needed to establish tenant context.

Document the resolution.

## C5. Cross-tenant attack prevention

Prevent:

- Reading another business's records.
- Updating another business's records.
- Deleting another business's records.
- Creating records against another business.
- Accessing another business through a manipulated URL.
- Switching to an unauthorized business.
- Reusing another user's membership identifier.

Test these scenarios against PostgreSQL with RLS enabled.

Do not substitute SQLite tests for PostgreSQL RLS tests.

If a real PostgreSQL test database is not configured, report that RLS integration tests are blocked. Do not claim they passed.

# 7. TASK D — ROLE-BASED ACCESS CONTROL

Implement a permission-based authorization system.

## D1. Required roles

### Super Admin
- Platform-level administrative role.
- Can manage platform configuration and business account status.
- Must not automatically receive unrestricted access to employee compliance documents or other sensitive tenant data.

### Business Admin
- Manage own business.
- Manage permitted business settings.
- Manage memberships and invitations.
- Access business-level application modules.

### Manager
- Access only authorized functions in assigned businesses.
- Cannot manage platform-level settings.
- Cannot grant themselves Business Admin privileges.

### Employee
- Access only permitted self-service functions.
- Cannot view other employees' private records by default.

## D2. Role and permission model

Use the Phase 1 roles and permissions design.

Implement permissions as explicit backend checks.

Examples:

- `business.read`
- `business.update`
- `membership.read`
- `membership.invite`
- `membership.update_role`
- `employee.read`
- `employee.update`
- `compliance.read`
- `compliance.update`
- `platform.business.manage`

The employee and compliance permissions may be defined now but must not be used to implement employee management features in this phase.

## D3. Backend authorization

Implement reusable dependencies or services for:

- Current authenticated user.
- Active business.
- Active business membership.
- Required permission.
- Platform administrator authorization.

Every protected endpoint must enforce authorization on the backend.

Frontend navigation visibility is not a security boundary.

## D4. Role assignment

Business Admins may manage memberships only within their own business and only within explicitly permitted role-assignment rules.

Prevent:

- Creating Super Admin accounts through normal business APIs.
- Self-promotion.
- Unauthorized role escalation.
- Assigning platform-level permissions to tenant users.
- Modifying memberships belonging to another tenant.

# 8. TASK E — FRONTEND AUTHENTICATION AND ONBOARDING

Integrate the frontend with the implemented backend.

Follow the existing UI specification.

## E1. Authentication pages

Create:

- Registration page.
- Login page.

Include:

- Form validation.
- Loading indicators.
- Error messages.
- Password visibility toggle.
- Responsive layout.
- Accessible labels.
- Clear user feedback.

Do not expose internal backend stack traces.

## E2. Protected routes

Implement route protection based on authentication state.

Unauthenticated users must be redirected to login where appropriate.

Do not treat frontend route protection as backend authorization.

## E3. Authentication state

Implement a safe authentication state management approach.

Requirements:

- Load current user on application initialization.
- Handle session expiry.
- Handle refresh failure.
- Handle logout.
- Avoid storing long-lived authentication credentials in localStorage.
- Avoid exposing refresh tokens to JavaScript when HttpOnly cookies are used.

## E4. Business onboarding UI

Create an initial business creation form.

Fields must match the backend business schema.

Implement:

- Form validation.
- Submission.
- Success state.
- Failure state.
- Redirect to the appropriate business application shell after success.

## E5. Business selection

If a user belongs to multiple businesses, provide a business selector.

Display:

- Business name.
- User's role in that business.
- Active business indicator.

Switching business must call the backend business-context endpoint.

Do not simply change a frontend state variable and assume the tenant has changed securely.

## E6. Role-aware navigation

Display navigation according to the user's authenticated role and available permissions.

For this phase, include only foundation navigation:

- Overview.
- Business settings.
- Team / memberships.
- Account settings.

Do not create functional employee, attendance, leave or compliance modules.

Display appropriate placeholders only if needed.

# 9. TASK F — DATABASE MIGRATIONS

Implement the database models and migrations required for Phase 2.

Use Alembic.

Requirements:

1. Inspect existing Phase 1 database models.
2. Avoid duplicate entities.
3. Create incremental migrations.
4. Add foreign keys.
5. Add indexes.
6. Add unique constraints.
7. Add appropriate check constraints.
8. Add RLS policies.
9. Document migration ordering.
10. Provide rollback instructions.

Separate application database permissions from migration permissions.

Do not use a production database connection.

Use a dedicated development/test PostgreSQL database or Neon development branch.

Do not run destructive migrations.

Do not reset existing data to make migrations pass.

If database access is unavailable, prepare the migration files, inspect them carefully and report what remains unverified.

# 10. TASK G — SECURITY AND AUDIT LOGGING

Implement foundational security controls.

Include:

- Password hashing.
- Secure token lifecycle.
- Session revocation.
- Login failure handling.
- Rate limiting or documented integration.
- CORS restrictions.
- CSRF protection where cookie authentication requires it.
- Input validation.
- Safe error responses.
- Security-sensitive audit events.

Audit events should cover:

- Successful login.
- Failed login, without storing passwords or tokens.
- Logout.
- Business creation.
- Business updates.
- Membership creation.
- Membership role changes.
- Business switching where appropriate.
- Session revocation.

Audit logs must not expose passwords, tokens, secrets, or unnecessary personal information.

Do not log full authentication headers or cookies.

# 11. TASK H — TESTING

Create meaningful backend and frontend tests.

## H1. Authentication tests

Test:

- Successful registration.
- Duplicate email rejection.
- Invalid password.
- Successful login.
- Invalid login.
- Access token validation.
- Expired token rejection.
- Refresh token rotation.
- Refresh token reuse detection.
- Logout.
- Logout-all.
- Current-user endpoint.

## H2. Business tests

Test:

- Business creation.
- Owner membership creation.
- Transaction rollback.
- Business listing.
- Business details.
- Business updates.
- Multiple business memberships.
- Unauthorized business access.
- Unauthorized business switching.

## H3. RBAC tests

Test:

- Business Admin permissions.
- Manager permissions.
- Employee permissions.
- Super Admin platform-level permissions.
- Role escalation prevention.
- Cross-business role isolation.

## H4. RLS tests

Use PostgreSQL with actual RLS policies enabled.

Create at least two fictional businesses and multiple users.

Verify that:

- Business A cannot access Business B records.
- Business A cannot modify Business B records.
- Business A cannot delete Business B records.
- A user cannot switch to an unauthorized business.
- Missing tenant context exposes no tenant-owned records.
- Transaction completion does not leak tenant context to another request.

Run these tests using the normal application database role, not a database owner or BYPASSRLS role.

## H5. Frontend tests

Test:

- Registration validation.
- Login validation.
- Protected route behavior.
- Authentication state restoration.
- Logout behavior.
- Business selection.
- Business switching.
- API error handling.

# 12. DEVELOPMENT AND TEST DATA

Use fictional test accounts and fictional businesses only.

Create a development-only bootstrap mechanism for the initial platform administrator.

Requirements:

- Must not expose a public Super Admin registration endpoint.
- Must not hardcode a password.
- Must require an explicit secret or secure setup input.
- Must be disabled or inaccessible in production.
- Must document the setup procedure.

Do not create default production credentials.

Do not seed real employee data.

# 13. OUT OF SCOPE

Do not implement:

- Employee CRUD.
- Employee document uploads.
- Right-to-work verification workflows.
- Visa management.
- Employment contract generation.
- Shift scheduling.
- Attendance.
- Leave management.
- Stripe integration.
- Email delivery.
- SMS delivery.
- Payroll.
- Production AWS deployment.

These belong to later phases.

# 14. DOCUMENTATION

Create or update:

`docs/security/AUTHENTICATION_DESIGN.md`

`docs/security/MULTI_TENANT_SECURITY.md`

`docs/security/RBAC_PERMISSION_MATRIX.md`

`docs/database/DATABASE_DESIGN.md`

`docs/api/API_ENDPOINTS.md`

`README.md`

`AGENTS.md`, only if additional permanent implementation rules are needed.

Document:

- Authentication architecture.
- Token lifecycle.
- Cookie and CSRF approach.
- Business onboarding flow.
- Membership model.
- Tenant context lifecycle.
- RLS policy behavior.
- Role and permission matrix.
- API endpoints.
- Migration and development setup.
- Test instructions.

# 15. REQUIRED COMPLETION REPORT

Create:

`docs/P2_FINAL_REPORT.md`

Use this structure.

## 1. Executive summary

Describe what was implemented.

## 2. Authentication

List endpoints, token design and session handling.

## 3. Business onboarding

Describe business creation and membership flow.

## 4. Multi-tenancy

Explain tenant context and business membership verification.

## 5. RLS

List protected tables and actual policies.

Distinguish implemented policies from merely documented policies.

## 6. RBAC

Provide the role and permission matrix.

## 7. Frontend

List pages, routes, forms and integrations.

## 8. Database migrations

List migration files and their purpose.

## 9. Security controls

Summarize implemented protections.

## 10. Test results

Use actual executed commands and results.

| Test category | Status | Evidence |
|---|---|---|
| Authentication | PASS/FAIL | Actual test result |
| Business onboarding | PASS/FAIL | Actual test result |
| RBAC | PASS/FAIL | Actual test result |
| PostgreSQL RLS | PASS/FAIL/BLOCKED | Actual test result |
| Frontend build | PASS/FAIL | Actual build |
| Frontend tests | PASS/FAIL | Actual test result |
| Migration validation | PASS/FAIL/BLOCKED | Actual result |

## 11. Known issues

List all incomplete work and blockers.

## 12. Phase 3 readiness

Explain whether the application is ready for employee and HR module implementation.

# 16. DEFINITION OF DONE

Phase 2 is complete only when:

1. Authentication works.
2. Passwords are securely hashed.
3. Token rotation and revocation work.
4. Business registration and onboarding work.
5. Memberships are tenant-scoped.
6. Multiple business memberships work.
7. Active business switching is verified by the backend.
8. RBAC is enforced on backend endpoints.
9. PostgreSQL RLS policies are implemented.
10. Cross-tenant access tests are executed against PostgreSQL.
11. Frontend authentication and onboarding work.
12. Database migrations are validated.
13. Security documentation is updated.
14. `docs/P2_FINAL_REPORT.md` is complete.

Do not report blocked or unexecuted tests as successful.

Do not automatically move to Phase 3.

# FINAL EXECUTION INSTRUCTION

Implement Phase 2 incrementally.

After the audit, produce a short implementation plan.

Then work through authentication, business onboarding, tenant isolation, RBAC, frontend integration and tests in logical groups.

After each group, validate the implementation before continuing.

Do not delete or rewrite working Phase 1 functionality without justification.

Do not generate unnecessary files.

Do not introduce shortcuts that weaken tenant isolation.

At completion, generate the final report and stop.

Wait for human review and approval before starting Phase 3.