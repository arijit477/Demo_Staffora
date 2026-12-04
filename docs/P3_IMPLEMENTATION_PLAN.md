# Staffora — Phase 3 Implementation Assessment & Plan

**Phase:** Phase 3 — Employee Management & HR Compliance  
**Date:** 2026-12-04  
**Status:** Stage 0 Complete — Ready for Stage 1 Execution

---

## 1. Existing Repository & Phase 2 Verification

Audited existing codebase and reports (`AGENTS.md`, `SYSTEM_ARCHITECTURE.md`, `UI_UX_SPECIFICATION.md`, `PRD.md`, `P2_FINAL_REPORT.md`, `P2_SECURITY_VERIFICATION_REPORT.md`):

- **Reusable Backend Foundations**:
  - `app/database/base.py`: `Base`, `UUIDPrimaryKeyMixin`, `TimestampMixin`, `TenantMixin`.
  - `app/database/session.py`: Async SQLAlchemy 2.0 + `asyncpg` + `prepare_asyncpg_url()` + `set_rls_user_context()` / `set_rls_tenant_context()`.
  - `app/api/dependencies.py`: `get_auth_context`, `get_current_business`, `resolve_verified_tenant_context`, `require_permission`.
  - `app/modules/audit/service.py`: `record_audit_event()` writing to immutable `audit_logs`.
  - `app/modules/rbac/service.py`: `ensure_rbac_seeded()` + `get_permissions_for_role()`.
- **Reusable Frontend Foundations**:
  - `src/services/apiClient.ts`: `apiGet`, `apiPost`, `apiPatch`, CSRF double-submit, `HttpOnly` cookie refresh-on-401.
  - `src/stores/authStore.ts`: Zustand in-memory auth & active business state.
  - `src/app/layouts/AppShell.tsx`: Deep Navy / Teal responsive shell with permission-aware sidebar.
  - `src/components/ui/`: `Badge`, `Card`.
- **Dependency Note**: `python-multipart` is required by FastAPI for `UploadFile` multipart document uploads in Stage 3 (will be added to `backend/pyproject.toml`).
- **Architectural Blockers**: None. Neon PostgreSQL 18.7 dev branch, Alembic, and `staffora_app` (`NOBYPASSRLS`) role are operational.

---

## 2. Granular RBAC Extension

Reuses existing roles (`super_admin`, `business_admin`, `manager`, `employee`) and extends permissions minimally where security boundaries require separation:

| Permission Code | Purpose | `business_admin` | `manager` | `employee` | `super_admin` |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `employee.read` | View employee directory & profiles | Yes | Yes | Self only via `/me` | No |
| `employee.update` | Create/edit employee profiles & statuses | Yes | Yes | No | No |
| `employee.salary.read` | View salary/hourly pay fields | Yes | **No** | Self only via `/me` | No |
| `employee.salary.update` | Edit salary/hourly pay fields | Yes | **No** | No | No |
| `contract.read` | View contracts & versions | Yes | Yes | Self only | No |
| `contract.update` | Create/version/archive contracts | Yes | No | No | No |
| `document.read` | View & download employee documents | Yes | Yes | Self only | No |
| `document.upload` | Upload documents & new versions | Yes | Yes | No | No |
| `document.archive` | Archive employee documents | Yes | No | No | No |
| `compliance.read` | View RTW, visa records & overview | Yes | Yes | Self only | No |
| `compliance.update` | Create/update RTW & visa records | Yes | No | No | No |
| `reminder.read` | View compliance reminders | Yes | Yes | No | No |
| `reminder.manage` | Create, assign, complete reminders | Yes | Yes | No | No |

---

## 3. Security-Sensitive Relationships

1. **Composite Tenant Foreign Keys**: `employees`, `employee_contracts`, `employee_documents`, `employee_right_to_work_records`, `employee_visa_records` expose `UNIQUE(id, business_id)` so child records (`versions`, `history`, `reminders`) reference `(parent_id, business_id)`—making cross-tenant linking impossible in PostgreSQL.
2. **Account Linkage**: `employees.user_id` is validated against `user_business_memberships` for the active `business_id` before linking.
3. **Private Document Storage**: Local private storage (`backend/storage/` gitignored) behind a `StorageBackend` interface compatible with AWS S3 pre-signed URLs; downloads stream only after verifying auth + active business + permission + employee/document ownership.

---

## 4. Staged Execution Plan

- **Stage 1**: SQLAlchemy models, Alembic migration (`0003_phase3_hr_compliance`), RBAC permission seed update, fail-closed RLS on all 11 new tables, and PostgreSQL RLS tests.
- **Stage 2**: `employees` module (profiles, non-sequential `EMP-XXXXXXXX` codes, lifecycle state machine, server-side search/filter/pagination, employment details + history, salary RBAC) + Frontend Directory, Create/Edit, Profile tabs.
- **Stage 3**: `contracts` & `documents` modules + `StorageBackend` (MIME + magic-byte signature validation, version history, authorized download, archive) + Frontend Contracts/Documents UI.
- **Stage 4**: `compliance` module (Right-to-Work records, Visa records, `employee_compliance_history`, centralized `Europe/London` expiry tiering) + Frontend RTW/Visa tabs.
- **Stage 5**: `reminders` & HR compliance dashboard (`GET /api/v1/dashboard/hr-overview`, `GET /api/v1/compliance/overview`, reminder CRUD/assign/complete) + Frontend Compliance Dashboard & Reminders UI.
- **Stage 6**: Full backend, PostgreSQL RLS, and frontend regression tests, lint/typecheck/build, documentation (`P3_DATABASE_SCHEMA.md`, `P3_API_DOCUMENTATION.md`, `P3_SECURITY_REVIEW.md`, `P3_FINAL_REPORT.md`, `SYSTEM_ARCHITECTURE.md`, `PRD.md`).
