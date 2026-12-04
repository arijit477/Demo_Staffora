# STAFFORA — PHASE 1 COMPLETE IMPLEMENTATION PROMPT
## Project Foundation, Database Architecture, Application Scaffolding & Development Environment

**Project:** Staffora  
**Phase:** Phase 1 — Project Foundation & Architecture  
**Execution mode:** Inspect → Plan → Implement → Validate → Report  
**Development approach:** Production-oriented foundation, modular monolith  
**Important:** Complete Phase 1 only. Do not start Phase 2.

---

# 1. YOUR ROLE

Act as a Senior Software Architect, Senior Full-Stack Engineer, Database Architect and DevOps Engineer.

You are responsible for completing the entire Phase 1 foundation of Staffora.

This is a multi-tenant HR and employee compliance SaaS platform targeting UK small and medium-sized businesses, including restaurants, takeaways, salons, barbershops and other businesses.

The application will eventually provide:

- Employee management
- Employment documentation
- Right-to-work record management
- Visa and compliance expiry tracking
- Employment contracts
- Staff scheduling
- Attendance tracking
- Leave management
- Notifications and reminders
- Subscription management
- Business administration
- Platform administration

The application must be designed for future commercial deployment.

Do not create a throwaway prototype.

---

# 2. CRITICAL EXECUTION RULES

Before making any changes:

1. Inspect the complete existing project structure.
2. Read the existing `AGENTS.md`.
3. Read:
   - `README.md`
   - `docs/architecture/SYSTEM_ARCHITECTURE.md`
   - `docs/architecture/UI_UX_SPECIFICATION.md`
   - `docs/requirements/PRD.md`
   - `docs/P1_1_REPORT.md`
   - `.env.example`
   - `docker-compose.yml`
4. Identify completed work and missing work.
5. Preserve existing architecture decisions.
6. Do not recreate files that already exist unnecessarily.
7. Do not overwrite documentation without first checking its contents.
8. Do not introduce unnecessary dependencies or architectural complexity.

If a requirement conflicts with existing approved architecture, document the conflict and explain your proposed resolution before making a major change.

**Folder structure discipline:**

- Follow the existing project structure.
- Do not create random root-level files.
- Do not create duplicate service, repository, utility or configuration layers.
- Keep modules logically separated.
- Every new directory must have a clear architectural purpose.
- Avoid unnecessary abstractions.

---

# 3. APPROVED TECHNOLOGY STACK

Use the following technologies.

## Frontend

- React
- TypeScript
- Vite
- Tailwind CSS
- shadcn/ui
- React Router
- TanStack Query
- Zustand, only where shared client state is needed
- React Hook Form
- Zod
- Lucide icons

## Backend

- Python
- FastAPI
- SQLAlchemy 2.0
- Pydantic
- Alembic
- PostgreSQL
- Pytest
- Uvicorn

Use `uv` for Python dependency and environment management.

## Database

- Neon Serverless PostgreSQL
- PostgreSQL Row-Level Security
- SQLAlchemy 2.0
- Alembic

## Infrastructure

- Docker
- Docker Compose
- Redis
- AWS-compatible architecture
- Private S3-compatible object storage architecture

## Future integrations

Design the architecture to accommodate:

- Stripe payments
- Amazon SES email
- Twilio SMS
- Celery background jobs

Do not implement these integrations in Phase 1.

---

# 4. TASK A — AUDIT AND COMPLETE ARCHITECTURE DOCUMENTATION

Review the existing architecture documents and make corrections only where necessary.

Ensure the documentation explains:

### A1. System architecture

- Modular monolith architecture.
- Frontend/backend separation.
- API communication.
- Service and database responsibilities.
- Background job architecture.
- External integration boundaries.
- Error handling.
- Logging and monitoring strategy.

### A2. Application portals

Document the responsibilities of:

1. Super Admin
2. Business Admin
3. Manager
4. Employee

Super Admin must not receive unrestricted default access to confidential employee records.

Any exceptional administrative access must have appropriate authorization and audit logging.

### A3. Core application modules

Document the boundaries and responsibilities of:

- Authentication and authorization
- Business management
- Employee management
- Compliance management
- Document management
- Employment contracts
- Workforce scheduling
- Attendance
- Leave management
- Billing and subscriptions
- Notifications
- Reporting
- Audit logging

### A4. Architecture constraints

Document why Staffora uses:

- A modular monolith rather than microservices.
- Shared PostgreSQL rather than separate databases per tenant.
- PostgreSQL RLS for tenant isolation.
- Private object storage for employee documents.
- Background processing for asynchronous operations.

Deliverable:

`docs/architecture/SYSTEM_ARCHITECTURE.md`

---

# 5. TASK B — COMPLETE DATABASE ARCHITECTURE

This is a critical part of Phase 1.

Design a complete database architecture suitable for the Staffora MVP.

Do not connect to or provision a real production database.

Do not expose credentials or use real employee information.

## B1. Required entities

Design the database around the following entities.

### Identity and tenancy

- users
- businesses
- business_locations
- user_business_memberships
- roles
- permissions
- role_permissions

### Employee management

- employees
- employment_details
- employment_contracts
- employee_documents

### Compliance

- right_to_work_checks
- visa_records
- compliance_reminders

### Workforce management

- shifts
- attendance_records
- break_records
- leave_requests
- leave_balances

### Billing

- subscription_plans
- subscriptions
- payment_records

### Platform operations

- notification_logs
- audit_logs

You may introduce additional entities only when necessary.

Explain why each additional entity is required.

## B2. Database design requirements

For every entity, define:

- Table name
- Primary key
- Foreign keys
- Important columns
- Data types
- Nullability
- Unique constraints
- Check constraints
- Relationships
- Tenant ownership
- Indexing requirements

Use UUID primary keys where appropriate.

Use timezone-aware timestamps.

Use consistent naming conventions.

Include `created_at` and `updated_at` where appropriate.

Use explicit deletion and retention policies. Do not cascade-delete sensitive employee compliance records without a documented justification.

## B3. Multi-tenant database design

Staffora uses a shared PostgreSQL database.

Every tenant-owned record must be associated with the correct business.

Define:

- Business ownership relationships.
- Tenant-aware foreign keys where necessary.
- Unique constraints scoped to a business.
- Tenant-aware indexes.
- Tenant isolation rules.
- Cross-tenant relationship prevention.

The backend must never trust a `business_id` supplied by the frontend.

The authenticated user and verified membership must determine the active tenant context.

## B4. PostgreSQL Row-Level Security

Design a fail-closed RLS architecture.

Use:

`app.current_business_id`

as the transaction-scoped tenant context, subject to the final architecture review.

Document:

- How the tenant context is established.
- How the context is cleared automatically at transaction completion.
- How pooled database connections are handled.
- How background jobs establish tenant context.
- How missing tenant context behaves.
- How RLS policies are applied.
- How migration roles differ from application roles.
- How database owner and BYPASSRLS privileges are restricted.

**Important security requirements:**

1. Missing tenant context must not expose tenant-owned rows.
2. Tenant context must be set within the transaction.
3. Use transaction-local PostgreSQL settings, not persistent session-level settings.
4. Application queries must run under a role that cannot bypass RLS.
5. Migration privileges must be separated from normal application privileges.
6. Never rely exclusively on application-level filters for tenant security.
7. Avoid connection-pool tenant-context leakage.

Explain how this design will work with Neon pooled connections.

## B5. Database ERD

Create a clear Entity Relationship Diagram.

Save it as:

`docs/database/STAFFORA_ERD.md`

Use Mermaid ER diagram syntax.

The diagram must show:

- Core entities
- Primary and foreign keys
- Important one-to-many relationships
- Membership relationships
- Tenant ownership
- Employee-related relationships
- Compliance relationships
- Workforce relationships
- Billing relationships

Avoid making the diagram unnecessarily complicated.

## B6. Database documentation

Create:

`docs/database/DATABASE_DESIGN.md`

Include:

1. Database overview.
2. Entity catalogue.
3. Relationships.
4. Column and data-type decisions.
5. Tenant isolation strategy.
6. RLS design.
7. Indexing strategy.
8. Data retention considerations.
9. Migration strategy.
10. Security considerations.
11. Open technical decisions.

Do not generate actual production Alembic migrations in this task.

---

# 6. TASK C — BACKEND APPLICATION SCAFFOLD

Build the initial FastAPI application shell inside the existing `backend/` directory.

Follow the agreed modular monolith architecture.

Suggested organization:

backend/
  app/
    api/
      v1/
    core/
    database/
    middleware/
    models/
    schemas/
    services/
    tasks/
    modules/
    main.py
  tests/
  alembic/
  pyproject.toml
  uv.lock
  .env.example

Adapt this structure if the existing architecture provides a better arrangement.

Do not create empty abstractions for every future module.

## C1. Backend foundation

Implement:

- FastAPI application entry point.
- Application configuration.
- Environment variable loading.
- API version prefix `/api/v1`.
- Centralized exception handling.
- Structured logging configuration.
- CORS configuration.
- Request ID middleware, if appropriate.
- Basic health endpoints.
- OpenAPI documentation configuration.

## C2. Health endpoints

Implement:

`GET /api/v1/health`

Expected response:

- Application status
- Application name
- API version

Implement:

`GET /api/v1/health/ready`

This endpoint should eventually verify dependencies.

For now, it may report database and Redis as unconfigured or unavailable when no connection is supplied.

Do not falsely report dependencies as healthy.

## C3. Database integration foundation

Prepare:

- SQLAlchemy 2.0 configuration.
- Async or synchronous database approach, with a documented reason.
- Database session lifecycle.
- Neon connection configuration.
- Alembic configuration.
- Transaction management foundation.

Choose one consistent SQLAlchemy approach. Do not mix async and synchronous session patterns.

Do not execute migrations against an actual production database.

## C4. Security foundation

Prepare architecture-compatible placeholders for:

- Authentication dependencies.
- Current-user resolution.
- Current-business context.
- Permission checking.
- RLS transaction context.

Do not implement real authentication or authorization features yet.

Do not create insecure placeholder authentication that could accidentally be used as production authentication.

## C5. Backend tests

Create initial tests for:

- Application startup.
- Health endpoint.
- Readiness endpoint.
- API routing.
- Configuration validation.
- Error response behavior.

Run the tests.

---

# 7. TASK D — FRONTEND APPLICATION SCAFFOLD

Build the initial React application inside `frontend/`.

Use:

- React
- TypeScript
- Vite
- Tailwind CSS
- shadcn/ui
- React Router
- TanStack Query
- Zustand only where necessary
- React Hook Form
- Zod

## D1. Suggested structure

frontend/
  src/
    app/
      router/
      providers/
      layouts/
    assets/
    components/
      ui/
      common/
    features/
    hooks/
    services/
    stores/
    types/
    utils/
    main.tsx

Keep the structure clean.

Do not create empty implementation folders for every planned module unless they are required.

## D2. Application shell

Create:

- Main application entry point.
- Router configuration.
- Global providers.
- Global CSS.
- Theme tokens.
- API client configuration.
- Environment configuration.
- Error boundary.
- Not-found page.

## D3. Basic UI foundation

Implement a small, professional foundation screen that validates the design system.

The screen should include:

- Staffora branding as a temporary text-based wordmark.
- A clean application shell.
- A simple navigation/sidebar placeholder.
- Main content area.
- Responsive layout.
- Basic status indicators.

Do not build actual HR dashboards, employee management pages or operational workflows.

## D4. Design system

Follow the existing `UI_UX_SPECIFICATION.md`.

Use:

- Deep navy as the primary structural color.
- Teal as the accent color.
- White and neutral backgrounds.
- Consistent typography.
- Consistent spacing.
- Accessible contrast.
- Responsive layouts.
- WCAG AA-oriented practices.

Use shadcn/ui components where appropriate.

Avoid excessive gradients, unnecessary animations and decorative clutter.

## D5. Frontend API communication

Create a reusable API client.

Configure the API base URL through environment variables.

Connect the application shell to:

`GET /api/v1/health`

Display the backend connection status.

Handle:

- Loading state.
- Successful response.
- Backend unavailable state.
- Request timeout.
- Unexpected response.

Do not hardcode deployment URLs.

## D6. Frontend validation

Run:

- TypeScript type checking.
- ESLint.
- Production build.

Resolve errors before reporting completion.

---

# 8. TASK E — DEVELOPMENT ENVIRONMENT AND DOCKER

Complete the root `docker-compose.yml`.

Provide a development environment for:

- Backend API.
- Frontend development server, if practical.
- Redis.

PostgreSQL may be provided through Neon rather than a local container.

Do not force the application to require production credentials to start.

Ensure:

- Environment variables are configurable.
- Services have appropriate health checks where practical.
- Internal service communication works.
- Ports are documented.
- Volumes are used appropriately.
- Secrets are not committed.
- Startup instructions are documented.

If a service cannot run without external credentials, document the exact limitation rather than pretending it works.

Create or update:

- `.env.example`
- `.gitignore`
- Docker configuration files
- Development setup documentation

Do not place real credentials in any file.

---

# 9. TASK F — TESTING AND VALIDATION

Perform the following checks.

## Backend

- Dependencies install successfully using `uv`.
- FastAPI application starts.
- Health endpoint works.
- Readiness endpoint reports dependency status accurately.
- Tests pass.
- No hardcoded secrets exist.

## Frontend

- Dependencies install successfully.
- TypeScript checks pass.
- Linting passes.
- Production build succeeds.
- Health API integration works when the backend is available.
- Responsive application shell renders correctly.

## Infrastructure

- Docker Compose configuration is valid.
- Redis starts successfully where Docker is available.
- Environment configuration is documented.
- No real credentials are committed.

## Database design

- All planned core entities are documented.
- ERD is valid Mermaid syntax.
- Foreign-key relationships are coherent.
- Tenant ownership is defined.
- RLS design is fail-closed.
- Connection pooling concerns are documented.
- Sensitive data retention considerations are included.

Do not claim that RLS has been tested against a real database when no database has been provisioned.

---

# 10. SECURITY AND PRIVACY REQUIREMENTS

Staffora will handle sensitive employee and employment-related information.

Follow these principles:

- Use fictional data only.
- Do not use real employee documents.
- Do not use real visa or passport information.
- Do not store production credentials.
- Do not expose sensitive information through logs.
- Do not make S3 buckets public.
- Do not trust frontend tenant identifiers.
- Do not bypass tenant isolation.
- Do not provide unrestricted Super Admin access.
- Do not implement real employee data collection in Phase 1.

Document that UK GDPR compliance requires organizational, contractual and operational controls in addition to software features.

The platform must not claim that storing a right-to-work check or visa record constitutes legal verification of an employee's eligibility to work.

---

# 11. STRICTLY OUT OF SCOPE

Do not implement:

- User registration.
- Login and logout.
- JWT authentication.
- Password reset.
- Business onboarding.
- Employee CRUD.
- Employee dashboards.
- Real compliance workflows.
- Document uploads.
- Visa verification.
- Shift scheduling.
- Attendance recording.
- Leave requests.
- Stripe integration.
- Email sending.
- SMS sending.
- Celery workers.
- Production deployment.
- AWS resource provisioning.
- Production database migrations.
- Real customer data.

These belong to later phases.

Do not start Phase 2.

---

# 12. REQUIRED FINAL DELIVERABLES

At the end, ensure the following files exist and are updated.

### Architecture

- `docs/architecture/SYSTEM_ARCHITECTURE.md`
- `docs/architecture/UI_UX_SPECIFICATION.md`

### Requirements

- `docs/requirements/PRD.md`

### Database

- `docs/database/DATABASE_DESIGN.md`
- `docs/database/STAFFORA_ERD.md`

### Project foundation

- `AGENTS.md`
- `README.md`
- `.gitignore`
- `.env.example`
- `docker-compose.yml`

### Backend

- FastAPI application scaffold.
- Configuration.
- Health endpoints.
- Database integration foundation.
- Initial tests.
- `pyproject.toml`.
- `uv.lock`.

### Frontend

- React + TypeScript + Vite scaffold.
- Tailwind and shadcn/ui foundation.
- Router and providers.
- API client.
- Responsive application shell.
- Health integration.

### Completion report

Create:

`docs/P1_FINAL_REPORT.md`

---

# 13. FINAL REPORT FORMAT

The completion report must contain:

## 1. Executive summary
What was completed in Phase 1.

## 2. Existing architecture audit
What was retained, changed or corrected from Phase 1.1.

## 3. Database architecture
Entities, relationships, tenant model and RLS approach.

## 4. Backend implementation
Files created and functionality verified.

## 5. Frontend implementation
Files created and functionality verified.

## 6. Infrastructure
Docker configuration and environment setup.

## 7. Testing results
Show actual commands and their results.

Use a table:

| Validation | Status | Details |
|---|---|---|
| Backend startup | PASS/FAIL | Actual result |
| Backend tests | PASS/FAIL | Actual result |
| Frontend build | PASS/FAIL | Actual result |
| TypeScript check | PASS/FAIL | Actual result |
| Docker validation | PASS/FAIL/BLOCKED | Actual result |
| Database design | PASS/FAIL | Actual result |
| RLS implementation | NOT IMPLEMENTED | Design only |

Never report a test as passed unless it was actually executed.

## 8. Folder structure
Show the final project tree.

## 9. Outstanding issues
List unresolved decisions, dependencies and blockers.

## 10. Phase 2 readiness
Explain whether the project is ready for the SaaS foundation phase.

---

# 14. DEFINITION OF DONE

Phase 1 is complete only when:

1. Existing architecture documentation has been reviewed.
2. Database design is documented.
3. ERD is created.
4. Multi-tenant data ownership is defined.
5. RLS architecture is documented.
6. Backend scaffold runs.
7. Frontend scaffold builds.
8. Frontend can communicate with the backend health endpoint.
9. Development infrastructure is documented and validated.
10. Initial tests pass or all blockers are explicitly reported.
11. No out-of-scope features have been implemented.
12. `docs/P1_FINAL_REPORT.md` is complete.

Do not move to Phase 2 automatically.

Stop after Phase 1 and wait for human review and approval.

---

# FINAL INSTRUCTION

Work carefully and incrementally.

Do not try to generate the entire codebase in one unverified operation.

Inspect existing files, plan changes, implement in logical groups, and validate after each group.

Prioritize architectural consistency, security, maintainability and a clean project structure over speed.

The objective is to establish a reliable foundation for a commercial multi-tenant SaaS platform—not to create a large number of files or premature features.

**Complete Phase 1, produce the final report, and stop.**