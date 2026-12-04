# Staffora — Phase 4 Implementation Assessment & Plan

**Phase:** Phase 4 — Workforce Management (Shift Scheduling, Attendance & Leave Management)  
**Date:** 2026-12-04  
**Status:** Stage 0 Complete — Ready for Stage 1 Execution

---

## 1. Repository Audit & Reusable Components

- **Existing Foundations**:
  - `app/api/dependencies.py`: `get_current_business`, `require_permission`, `TenantContext`.
  - `app/database/session.py`: `set_rls_tenant_context`, `prepare_asyncpg_url`, `get_db`.
  - `app/modules/employees/models.py`: `Employee`, `EmployeeEmploymentDetails`.
  - `app/modules/businesses/models.py`: `Business` (`timezone` default `Europe/London`, `holiday_year_start_month`), `BusinessLocation`.
  - `app/modules/audit/service.py`: `record_audit_event()`.
  - `frontend/src/app/layouts/AppShell.tsx` & `frontend/src/services/apiClient.ts`: Deep Navy/Teal responsive shell, permission-aware sidebar, CSRF/cookie client.
- **Architectural Blockers**: None. Neon PostgreSQL 18.7, `staffora_app` (`NOBYPASSRLS`), and Alembic `0003_phase3_hr_compliance` are verified.

---

## 2. Concurrency, RLS & Timezone Risks Addressed

1. **Duplicate Clock-In Prevention**: Partial unique index `uq_attendance_active_employee` on `attendance_sessions(business_id, employee_id) WHERE clock_out_at IS NULL` + `IntegrityError` handling guarantees two concurrent clock-in requests cannot create duplicate active sessions.
2. **Double Leave Approval / Double Balance Deduction Prevention**: Approval transitions use an atomic conditional update (`WHERE id = :id AND status = 'pending'`) and `SELECT ... FOR UPDATE` (on PostgreSQL) on `employee_leave_balances`, ensuring concurrent approval requests cannot double-deduct leave balances.
3. **Timezone & DST Handling**: All timestamps are stored as UTC `TIMESTAMPTZ`; business-local calendar conversion uses `ZoneInfo(business.timezone)` (default `Europe/London`), handling GMT/BST transitions and shifts crossing midnight (`ends_at > starts_at`).
4. **Tenant Isolation & Self-Action Prevention**: All 11 new tables enforce `ENABLE` + `FORCE ROW LEVEL SECURITY` (`business_id = app.current_business_id`). Employees cannot approve their own leave requests or modify their own attendance records.

---

## 3. Granular RBAC Extension

- **Scheduling**: `schedule.read`, `schedule.create`, `schedule.update`, `schedule.publish`, `schedule.assign`
- **Attendance**: `attendance.read`, `attendance.clock`, `attendance.correct`, `attendance.review`
- **Leave**: `leave.read`, `leave.request`, `leave.approve`, `leave.manage`, `leave.balance.read`, `leave.balance.manage`
- **Role Mapping**:
  - `business_admin`: all scheduling, attendance, and leave permissions.
  - `manager`: `schedule.*`, `attendance.read/correct/review`, `leave.read/approve/balance.read`.
  - `employee`: `attendance.clock`, `leave.request`, `leave.balance.read` (plus self-scoped reads for own schedule, availability, attendance, and leave requests).
  - `super_admin`: platform-only (`platform.business.manage`), no tenant workforce access.
