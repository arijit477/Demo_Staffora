# AGENTS.md — Staffora Engineering & Agent Standards

This file governs all human and AI-agent contributions to **Staffora**, a commercial multi-tenant HR and employee compliance SaaS platform for UK small businesses (restaurants, takeaways, barbershops, hair salons, and other UK SMBs).

Every agent MUST read and follow these rules before proposing or writing code.

---

## 1. Mandatory Pre-Work Rules

1. **Inspect before creating**: Always inspect existing directories, modules, components, schemas, and documentation before creating any new file, helper, or component.
2. **No random file creation**: Only create files within the agreed project structure. Do not leave scratch scripts, test dumps, or ad-hoc markdown notes in the repository.
3. **Justify structural changes**: Any addition or modification to top-level directories, module boundaries, or shared architectural patterns must be documented and justified in `docs/architecture/` before implementation.
4. **No duplicate components or logic**: Reuse existing UI primitives, domain helpers, validation schemas, and repository utilities. Extract shared logic rather than copying it.
5. **No unnecessary dependencies**: Do not add Python or npm packages unless an existing standard library or approved dependency cannot cleanly solve the problem. Document any new dependency and its rationale.

---

## 2. Repository & Folder Organisation

```text
staffora/
├── frontend/               # React + TypeScript + Vite + Tailwind + shadcn/ui (feature-based)
├── backend/                # Python + FastAPI + SQLAlchemy 2 + Pydantic (modular monolith)
├── infrastructure/
│   ├── docker/             # Dockerfiles and container configs
│   ├── aws/                # AWS-compatible deployment definitions
│   └── scripts/            # Operational and CI helper scripts
├── docs/
│   ├── requirements/       # PRD and functional specifications
│   ├── architecture/       # System architecture and UI/UX specifications
│   ├── database/           # Schema, RLS, and Neon/Alembic documentation
│   ├── api/                # API contracts and conventions
│   ├── security/           # Threat models, RBAC, and compliance controls
│   └── deployment/         # Environments and runbooks
├── .gitignore
├── .env.example
├── docker-compose.yml
├── README.md
└── AGENTS.md
```

### Backend Organisation (Modular Monolith)
- Code lives under `backend/app/` organised by **domain modules** (e.g., `auth`, `businesses`, `employees`, `right_to_work`, `visas`, `documents`, `rotas`, `attendance`, `absences`, `billing`, `notifications`, `compliance`, `audit`) plus `core/` and `shared/`.
- Each module owns its `router.py`, `service.py`, `repository.py`, `models.py`, and `schemas.py` (or subpackages when a module grows).
- **Strict layer direction**: `Router (API)` -> `Service (Business Logic)` -> `Repository (Data Access)` -> `Database (SQLAlchemy / Neon PostgreSQL)`.
- Modules communicate through public service interfaces or domain events—never by importing another module's internal repository or ORM models directly for writes.

### Frontend Organisation (Feature-Based)
- Code lives under `frontend/src/` organised into `app/` (routing, providers, layouts), `features/<feature>/` (components, hooks, api, types), `components/ui/` (reusable shadcn/ui primitives), `lib/` (API client, utilities), and `types/`.
- Portal shells (`super-admin`, `business-admin`, `manager`, `employee`) compose feature modules according to role permissions.

---

## 3. Naming Conventions

| Scope | Convention | Example |
| :--- | :--- | :--- |
| Python files, modules, functions, variables | `snake_case` | `right_to_work_service.py`, `get_active_visa` |
| Python classes, Pydantic schemas, Exceptions | `PascalCase` | `EmployeeProfile`, `TenantAccessError` |
| Python constants | `UPPER_SNAKE_CASE` | `DEFAULT_PAGE_SIZE`, `MAX_UPLOAD_BYTES` |
| TypeScript/React components & component files | `PascalCase` | `ComplianceBadge.tsx`, `EmployeeTable.tsx` |
| TypeScript hooks, utilities, non-component files | `camelCase` | `useTenantContext.ts`, `formatUkDate.ts` |
| TypeScript feature folders | `kebab-case` | `right-to-work/`, `visa-tracking/` |
| Database tables & columns | `snake_case`, plural tables | `employees`, `right_to_work_checks`, `business_id` |
| URL routes & API paths | `kebab-case`, plural nouns | `/api/v1/right-to-work-checks` |

---

## 4. Python & Backend Standards

- **Python 3.12+** with full type annotations on all public functions, methods, and return types.
- **FastAPI**: Thin route handlers only. Validate input via Pydantic v2 models, inject dependencies (`Depends`), delegate to the service layer, and return typed response schemas.
- **SQLAlchemy 2.0**: Use modern `Mapped[...]` / `mapped_column(...)` declarative style and async sessions (`AsyncSession`). Never write raw SQL string interpolation.
- **Pydantic v2**: Separate request schemas (`*Create`, `*Update`), response schemas (`*Response`), and internal DTOs. Never expose ORM models directly from API endpoints.
- **Business logic isolation**: No SQL queries in routers; no HTTP `Request`/`Response` objects or `HTTPException` in services or repositories.
- **Linting & formatting**: Enforce `ruff` (lint + format) and `mypy` (strict type checking) in CI.
- **Testing**: `pytest` with `httpx.AsyncClient` for API integration tests and isolated unit tests for service logic.

---

## 5. TypeScript & Frontend Standards

- **TypeScript `strict: true`**: No `any`, no `@ts-ignore` without an inline justification, and explicit types for API responses and component props.
- **React**: Functional components only. Keep components small, composable, and focused on presentation or a single feature concern.
- **UI & Styling**: Use Tailwind CSS and `shadcn/ui` primitives. Do not introduce competing UI component libraries or ad-hoc CSS files.
- **Data fetching**: Centralise API calls in typed feature API modules; handle loading, empty, and error states explicitly on every view.
- **Accessibility**: Semantic HTML, keyboard navigation, visible focus rings, `aria-*` attributes on custom controls, and WCAG AA contrast.
- **Testing**: `vitest` + React Testing Library for unit/component tests; `playwright` for critical end-to-end portal flows.

---

## 6. Error-Handling Rules

1. **Domain exceptions**: Services raise explicit domain exceptions (e.g., `NotFoundError`, `PermissionDeniedError`, `ValidationError`, `ConflictError`, `TenantIsolationError`).
2. **Centralised HTTP mapping**: Global FastAPI exception handlers translate domain exceptions into a consistent JSON error envelope:
   ```json
   {
     "error": {
       "code": "RESOURCE_NOT_FOUND",
       "message": "Human-readable summary without internal details",
       "request_id": "uuid"
     }
   }
   ```
3. **Never swallow errors**: No bare `except:` or empty `catch {}` blocks. Log unexpected failures with structured context (`request_id`, `tenant_id` hash/UUID, module) without logging secrets or PII.
4. **No leakage**: Never return stack traces, SQL errors, or internal file paths in API responses.

---

## 7. API Conventions

- **Versioning**: All application endpoints live under `/api/v1/`.
- **Health checks**: `/health/live` (process alive) and `/health/ready` (DB/Redis connectivity) are unauthenticated and return minimal status.
- **Pagination**: List endpoints use consistent cursor or `page`/`page_size` query parameters with bounded maximums (e.g., `page_size <= 100`) and a standard paginated response wrapper (`items`, `total`, `page`, `page_size`).
- **Idempotency & Audit**: State-changing operations on compliance records (right-to-work, visas, contracts, attendance approvals) must emit an immutable audit log entry.
- **Tenant scoping**: Every tenant-owned endpoint resolves the authenticated `business_id` from verified session/JWT claims—never trust a client-supplied `business_id` alone without authorisation and RLS enforcement.

---

## 8. Documentation Requirements

- Every new backend module, service, and public function must have a concise docstring explaining purpose and non-obvious invariants.
- API changes must keep FastAPI OpenAPI metadata (`summary`, `description`, `responses`) accurate and update `docs/api/` when contracts change.
- Database schema or RLS changes must be reflected in `docs/database/` alongside Alembic migrations.
- Phase completion reports live in `docs/` (e.g., `docs/P1_1_REPORT.md`).

---

## 9. Security-First Development Principles

1. **Fictional data only**: Use strictly fictional placeholder names, businesses, and synthetic documents in seeds, tests, and examples. Never store real employee records or live visa/passport documents in the repository.
2. **No secrets in code**: Never commit `.env` files, API keys, JWT secrets, or database passwords. Use `.env.example` with `REPLACE_*` placeholders only.
3. **Strict multi-tenant isolation**: Enforce tenant boundaries in both application authorisation checks and PostgreSQL Row-Level Security (RLS).
4. **Super Admin privacy boundary**: Super Admin accounts manage platform health, tenants, and subscriptions—they MUST NOT have unrestricted access to confidential employee HR records, right-to-work documents, or personal data. Any emergency support access must be explicitly scoped, consented, time-bound, and audited.
5. **Least privilege & input validation**: Validate all file uploads (MIME type, size, extension, malware/content checks) and store compliance documents in private object storage accessed only via short-lived signed URLs.
