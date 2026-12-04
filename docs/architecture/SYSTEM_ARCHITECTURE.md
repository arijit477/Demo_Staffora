# Staffora — System Architecture Specification

**Document Status:** Phase 1.1 Foundation  
**Architecture Style:** Modular Monolith (Multi-Tenant SaaS)  
**Target Market:** UK Small & Medium Businesses (Restaurants, Takeaways, Barbershops, Hair Salons, and other UK SMBs)

---

## 1. Architectural Overview

Staffora is designed as a **multi-tenant Modular Monolith** backed by **Neon Serverless PostgreSQL** with **Row-Level Security (RLS)**, a **Redis** cache/queue broker, and a **feature-based React + TypeScript SPA**.

Choosing a modular monolith avoids premature distributed-systems overhead while enforcing strict internal module boundaries so individual domains (e.g., Compliance/Right-to-Work, Scheduling, Billing) can scale cleanly or be extracted later if required.

```mermaid
flowchart TB
    Client["Browser / Mobile Web (React + TypeScript + Vite + shadcn/ui)"]
    API["FastAPI API Layer (Routers, Auth, Validation, Rate Limiting)"]
    Services["Domain Service Layer (Business Rules, RBAC, Audit Events)"]
    Repos["Repository Layer (SQLAlchemy 2 Async Data Access)"]
    DB[("Neon Serverless PostgreSQL + RLS")]
    Redis[("Redis (Cache, Sessions, Task Queue)")]
    Worker["Background Worker (Expiry Alerts, Notifications, Reports)"]
    Ext["External Integrations (S3 Storage, Email/SMS, Stripe Billing, UK Gov RTW Links)"]

    Client -->|HTTPS JSON /api/v1| API
    API --> Services
    Services --> Repos
    Repos -->|Tenant-Scoped Session| DB
    Services --> Redis
    Redis --> Worker
    Worker --> Services
    Worker --> Ext
    Services --> Ext
```

---

## 2. Architectural Constraints & Rationale

Staffora's foundational architecture is governed by five deliberate constraints:

1. **Modular Monolith rather than Microservices**: Early-stage commercial SaaS velocity, atomic cross-domain transactions (e.g., employee onboarding + audit log), and single-pipeline deployment outweigh the operational overhead of distributed services. Strict internal module boundaries preserve future extraction options.
2. **Shared PostgreSQL rather than Separate Databases per Tenant**: UK SMB tenants (5–50 staff) would make database-per-tenant prohibitively expensive to migrate, pool, and monitor. A shared Neon PostgreSQL database scales to thousands of small businesses with single-schema Alembic migrations.
3. **PostgreSQL Row-Level Security (RLS) for Tenant Isolation**: Relying solely on `WHERE business_id = ...` in application code risks accidental data leaks from a single missed filter. Enforcing RLS at the database engine level (`NOBYPASSRLS` runtime role + transaction-local `app.current_business_id`) provides defence-in-depth.
4. **Private Object Storage for Employee Documents**: Passports, visas, and signed contracts are binary objects that bloat relational backups and connection memory. Storing them in private, encrypted S3-compatible buckets with short-lived pre-signed URLs keeps the database lean and access auditable.
5. **Background Processing for Asynchronous Operations**: Expiry scans, email/SMS notifications, and PDF compliance exports must not block HTTP request threads or exhaust database/external API timeouts. Redis-backed workers decouple slow I/O from user-facing latency.

---

## 3. Application Portals (Summary)

Staffora serves four distinct portals with strict RBAC separation (detailed in [PRD.md](../requirements/PRD.md)):

1. **Super Admin**: Platform operations, tenant provisioning/suspension, subscription oversight, and platform audit logs. **Does not** receive unrestricted default access to confidential employee HR, right-to-work, or visa records; any exceptional support access requires explicit authorization and immutable audit logging.
2. **Business Admin**: Full tenant control over business locations, employees, right-to-work checks, visa tracking, contracts, rotas, attendance, leave, billing, and tenant audit logs.
3. **Manager**: Location-scoped shift scheduling, attendance/timesheet approval, leave approval, and non-confidential compliance readiness alerts for scheduled staff.
4. **Employee**: Mobile-first self-service for shifts, clock-in/out, holiday requests, contract acknowledgements, and personal compliance status.

---

## 4. Technology Stack

| Layer | Technology | Rationale |
| :--- | :--- | :--- |
| **Frontend** | React, TypeScript, Vite, Tailwind CSS, shadcn/ui | Fast build tooling, strict type safety, accessible composable UI primitives |
| **Backend** | Python 3.12+, FastAPI, SQLAlchemy 2, Pydantic v2 | High-throughput async I/O, automatic OpenAPI contracts, strict schema validation |
| **Database** | Neon Serverless PostgreSQL, PostgreSQL RLS, Alembic | Database branching for dev/CI, serverless scaling, defence-in-depth tenant isolation |
| **Cache & Async** | Redis | Ephemeral caching, rate-limiting counters, background job brokering |
| **Infrastructure** | Docker, Docker Compose, AWS-compatible deployment | Reproducible local dev and portable cloud deployment (ECS/Fargate, S3, SES) |
| **Testing** | Pytest, Vitest, Playwright | Unit, API integration, component, and end-to-end verification |

---

## 5. Layer Responsibilities

### 5.1 Frontend (`frontend/`)
- **Organisation**: Feature-based structure (`src/features/<domain>/`) paired with portal shells (`super-admin`, `business-admin`, `manager`, `employee`) and shared `components/ui/`.
- **Responsibilities**:
  - Render role-appropriate navigation and views.
  - Perform client-side form validation for UX (never as a substitute for backend validation).
  - Manage server state, loading/empty/error states, and optimistic UI where safe.
  - Attach auth tokens/cookies and handle `401`/`403` session transitions cleanly.
- **Boundary**: Contains zero business-critical compliance calculations or authorisation decisions; all authority resides on the backend.

### 5.2 API Layer (`backend/app/modules/*/router.py` & `core/middleware`)
- **Responsibilities**:
  - Expose versioned REST endpoints under `/api/v1/`.
  - Authenticate requests (JWT / session verification) and extract `user_id`, `role`, and `business_id`.
  - Validate request payloads and query parameters via Pydantic v2 schemas.
  - Enforce rate limiting, CORS, security headers, and request correlation IDs.
  - Delegate immediately to the Service Layer and map domain exceptions to standard HTTP responses.
- **Boundary**: No SQL queries, no ORM session manipulation, and no business logic in route handlers.

### 5.3 Service Layer (`backend/app/modules/*/service.py`)
- **Responsibilities**:
  - Implement all business rules, state transitions (e.g., visa expiry status, holiday approval workflows, rota publication), and UK compliance rules.
  - Enforce fine-grained RBAC and tenant permissions.
  - Coordinate transactions across repositories within the module.
  - Emit structured audit log events and enqueue background jobs.
- **Boundary**: Framework-agnostic Python; does not import FastAPI `Request`/`Response` or `HTTPException`, and does not construct raw SQL.

### 5.4 Repository Layer (`backend/app/modules/*/repository.py`)
- **Responsibilities**:
  - Encapsulate all SQLAlchemy 2.0 `AsyncSession` queries, filters, pagination, and persistence operations.
  - Translate between ORM models and domain/DTO structures.
- **Boundary**: Contains no business decisions or cross-module orchestration. Every query executes inside a tenant-scoped database session.

### 5.5 Database Layer (Neon PostgreSQL + Alembic)
- **Responsibilities**:
  - Persist relational data with strong referential integrity (`FOREIGN KEY`, `CHECK`, `UNIQUE` constraints).
  - Enforce tenant isolation at the engine level via PostgreSQL Row-Level Security (RLS).
  - Manage schema evolution deterministically through Alembic migrations.

### 5.6 Background Task Processing (Redis + Worker)
- **Responsibilities**:
  - Execute scheduled and asynchronous workloads outside the HTTP request/response cycle:
    - Daily visa and right-to-work expiry scans (e.g., 90/60/30/7-day alerts).
    - Transactional email/notification dispatch.
    - Compliance report PDF/CSV generation.
    - Subscription webhook reconciliation.
- **Boundary**: Workers invoke Service Layer methods with explicit system/tenant context rather than bypassing business rules or writing directly to tables.

### 5.7 External Integrations (`backend/app/integrations/`)
- **Responsibilities**:
  - Wrap third-party APIs behind clean, testable adapter interfaces:
    - **Object Storage (AWS S3 / S3-compatible)**: Private encrypted storage for employee contracts and right-to-work evidence, accessed via short-lived pre-signed URLs.
    - **Notifications (AWS SES / SMTP / SMS provider)**: Outbound alerts and invitations.
    - **Billing (Stripe)**: SaaS subscription lifecycle, invoices, and webhook verification.
    - **UK Right-to-Work**: Reference/share-code workflow support (no scraping or unauthorised gov API bypass).

---

## 6. Modular Monolith Boundaries

Backend modules live under `backend/app/modules/`:

| Module | Primary Responsibility | Key Owned Entities |
| :--- | :--- | :--- |
| `auth` | Authentication, MFA/tokens, password resets, sessions | `users`, `sessions`, `refresh_tokens` |
| `businesses` | Tenant onboarding, business settings, locations/branches | `businesses`, `locations`, `business_memberships` |
| `employees` | Employee directory, profiles, roles, emergency contacts | `employees`, `employment_details` |
| `right_to_work` | UK RTW checks, share code tracking, check outcomes | `rtw_checks`, `rtw_check_history` |
| `visas` | Visa types, expiry dates, sponsorship/restriction notes | `visas`, `visa_alerts` |
| `documents` | Contracts, policies, signed acknowledgements, S3 metadata | `documents`, `document_acknowledgements` |
| `scheduling` | Workforce settings, weekly shift scheduling, availability, conflict checks | `workforce_settings`, `shifts`, `shift_assignments`, `employee_availability` |
| `attendance` | Server-timestamped clock-in/out, breaks, audited corrections, dashboard | `attendance_sessions`, `attendance_breaks`, `attendance_corrections` |
| `leave_management` | Leave types, requests, atomic approval/rejection, balances, calendar | `leave_types`, `leave_requests`, `leave_decisions`, `employee_leave_balances`, `leave_balance_transactions` |
| `billing` | Plans, Stripe customers/checkout/portal, webhooks, entitlements | `subscription_plans`, `billing_customers`, `business_subscriptions`, `billing_invoices`, `subscription_history`, `billing_events` |
| `notifications` | In-app centre, preferences, templates, transactional outbox, SES/Twilio | `notifications`, `notification_preferences`, `notification_templates`, `notification_outbox`, `notification_deliveries` |
| `compliance` | Readiness scores, expiry dashboards, exportable packs | Read-aggregated compliance views/services |
| `audit` | Immutable security and compliance audit trail | `audit_logs` |

### Cross-Module Communication Rules
1. A module **must never** import another module's `repository.py` or mutate another module's ORM tables directly.
2. Cross-module reads or writes go through the target module's **public service interface** or an **in-process domain event** (e.g., `EmployeeCreated`, `VisaExpiringSoon`).
3. Shared primitives (base ORM mixins, pagination, tenant context, domain exceptions) live in `backend/app/core/` and `backend/app/shared/`.

---

## 7. Neon Serverless PostgreSQL Planning

> **Note:** Per Phase 1.1 scope, no Alembic migrations or Neon cloud resources are created yet. This section defines the target architecture for Phase 1.2+.

### 7.1 Development & Production Environments
- **Development & CI**: Use **Neon Database Branching**. A `dev` branch (and ephemeral per-PR branches in CI) mirrors production schema with strictly fictional seed data.
- **Production**: Dedicated Neon production project/branch in an EU/UK region (e.g., `eu-west-2` London) for UK GDPR data residency alignment, with point-in-time recovery (PITR) enabled.

### 7.2 Connection Management & Pooling
- Neon provides both **pooled** (PgBouncer transaction-mode) and **direct** connection endpoints:
  - **Application runtime (`DATABASE_URL`)**: Connects via Neon's **pooled endpoint** using `asyncpg` + SQLAlchemy `AsyncEngine`. When running behind PgBouncer in transaction pooling mode, `statement_cache_size=0` (or `prepared_statement_cache_size=0`) must be configured in `asyncpg` connect args to prevent prepared-statement collisions.
  - **Migrations (`DATABASE_DIRECT_URL`)**: Alembic connects to Neon's **direct (unpooled) endpoint** so DDL locks and schema migrations run reliably without transaction-pooler interference.
- Configure conservative SQLAlchemy pool sizes (`pool_size=5`, `max_overflow=10`, `pool_pre_ping=True`, `pool_recycle=300`) suited to serverless compute auto-suspend/resume.

### 7.3 SQLAlchemy 2 Integration
- Use `create_async_engine` with `async_sessionmaker(expire_on_commit=False)`.
- All tenant-owned tables inherit a `TenantMixin` providing `business_id: Mapped[UUID]` indexed and constrained to `businesses.id`.
- Application code uses a dedicated database role (non-superuser, `NOBYPASSRLS`) so PostgreSQL RLS policies are always enforced at runtime.

### 7.4 Alembic Migration Strategy
- Single linear migration history under `backend/alembic/versions/`.
- Migrations manage:
  1. Table, index, and constraint creation.
  2. Enabling RLS (`ALTER TABLE ... ENABLE ROW LEVEL SECURITY; ALTER TABLE ... FORCE ROW LEVEL SECURITY;`).
  3. Creating explicit `CREATE POLICY` rules per tenant-scoped table.
- Every migration must be reversible (`upgrade` and `downgrade`) and tested against a Neon dev branch before production rollout.

### 7.5 PostgreSQL RLS & Tenant Context Handling
- **Fail-closed RLS policy pattern** on every tenant-scoped table:
  ```sql
  CREATE POLICY tenant_isolation_policy ON employees
    USING (business_id = NULLIF(current_setting('app.current_business_id', true), '')::uuid)
    WITH CHECK (business_id = NULLIF(current_setting('app.current_business_id', true), '')::uuid);
  ```
- **Per-transaction context binding**:
  - When a request enters an authenticated tenant-scoped endpoint, the DB session dependency opens a transaction and executes:
    ```sql
    SELECT set_config('app.current_business_id', :business_id, true);
    ```
    (`is_local = true` ensures the setting is scoped strictly to the current transaction and automatically cleared when returned to the pool—critical for PgBouncer and `AsyncSession` pooling).
  - If `app.current_business_id` is unset or empty, `NULLIF(..., '')::uuid` evaluates to `NULL`, and `business_id = NULL` evaluates to `NULL` (false), causing **zero rows** to be returned or mutated (**fail-closed**).
- **Platform-level tables** (e.g., `businesses`, `subscriptions`, `audit_logs` for platform events) use explicit role-scoped policies or separate service connections with strict RBAC.

---

## 8. Error Handling, Logging & Monitoring Strategy

### 8.1 Error Handling
- Services raise explicit domain exceptions (`NotFoundError`, `ValidationError`, `PermissionDeniedError`, `ConflictError`, `TenantIsolationError`).
- Global FastAPI exception handlers map domain exceptions to a uniform JSON error envelope containing `error.code`, `error.message`, and `request_id`—never leaking stack traces, SQL statements, or internal paths.

### 8.2 Logging & Monitoring
- **Structured JSON Logging**: Every request emits structured logs with `timestamp`, `level`, `request_id`, `method`, `path`, `status_code`, `duration_ms`, and `tenant_id` (UUID only—never employee PII, share codes, or secrets).
- **Health & Readiness**:
  - `GET /api/v1/health` reports liveness and application metadata.
  - `GET /api/v1/health/ready` verifies downstream dependencies (PostgreSQL, Redis) and accurately reports `degraded` / `unavailable` when unconfigured or unreachable.
- **Observability**: Designed for correlation-ID tracing across API -> Service -> Worker -> External Integrations, with alert hooks for 5xx spikes, failed background jobs, and RLS/auth anomalies.

---

## 9. Security Boundaries & Compliance Disclaimers

1. **Tenant Isolation**: Application-level `business_id` checks + PostgreSQL RLS (`NOBYPASSRLS` runtime role).
2. **Super Admin Privacy Boundary**:
   - Super Admins manage platform tenants, billing status, and system health.
   - Super Admins **do not** have unrestricted read access to confidential employee HR records, right-to-work documents, or personal data.
   - Any break-glass/support access must require explicit Business Admin consent, be time-limited, and be recorded in immutable audit logs.
3. **Document Storage**: Compliance documents (passports, visas, contracts) are never stored in PostgreSQL `BYTEA` or public buckets; they reside in private encrypted S3 buckets and are served only via short-lived signed URLs after RBAC verification.
4. **Secrets & Data Hygiene**: Zero real employee data, live visa documents, or production credentials in source control, logs, or non-production environments.
5. **Transport & Auth**: HTTPS/TLS everywhere, short-lived JWT access tokens, HTTP-only secure refresh cookies or rotated tokens, and Argon2/bcrypt password hashing.
6. **UK GDPR & Legal Compliance Disclaimer**:
   - Software controls alone do not constitute full UK GDPR compliance; organisational, contractual (DPAs, privacy notices), and operational controls are also required.
   - Storing a Right-to-Work check or visa record in Staffora **does not** constitute legal verification of an employee's eligibility to work—employers remain legally responsible for conducting valid Home Office checks.
