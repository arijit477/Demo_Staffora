# Staffora Phase 4 — Security, Concurrency & Compliance Review

## 1. Multi-Tenant Isolation & PostgreSQL RLS
- All 11 Phase 4 tables (`workforce_settings`, `shifts`, `shift_assignments`, `employee_availability`, `attendance_sessions`, `attendance_breaks`, `attendance_corrections`, `leave_types`, `leave_requests`, `leave_decisions`, `employee_leave_balances`, `leave_balance_transactions` — 12 tables total including `shift_assignments`) include `business_id` foreign keys to `businesses.id` with `ON DELETE CASCADE`.
- Alembic migration `20261204_0004_phase4_workforce.py` enables and forces Row-Level Security (`ENABLE ROW LEVEL SECURITY` + `FORCE ROW LEVEL SECURITY`) with `tenant_isolation_policy` (`business_id = NULLIF(current_setting('app.current_business_id', true), '')::uuid`) on every Phase 4 table.
- Verified against live Neon PostgreSQL 18.7 under non-superuser role `staffora_app` (`NOBYPASSRLS`) in `backend/tests/test_rls_postgres.py`.

## 2. RBAC & Privilege Boundaries
15 granular Phase 4 permissions were added to `rbac/service.py`:
- **Business Admin & Manager**: full scheduling, attendance review/correction, and leave approval/balance management.
- **Employee**: `attendance.clock`, `leave.request` (scoped strictly to their own employee record).
- **Auditor**: read-only `schedule.read`, `attendance.read`, `leave.read`, `leave.balance.read`.
- **Self-Approval & Self-Correction Blocks**:
  - `approve_leave_request` explicitly rejects (`403 PermissionDeniedError`) if the leave request's `employee.user_id == tenant.user.id`.
  - `correct_attendance` explicitly rejects (`403 PermissionDeniedError`) if the attendance session's `employee.user_id == tenant.user.id`.
- **Leave Reason Privacy**: `reason` is omitted (`None`) when viewed by users who lack `leave.read` and are not the requester.

## 3. Server-Side Time, Timezone & DST Handling
- All shift, attendance, and audit timestamps are stored in **UTC** (`DateTime(timezone=True)`).
- Clock-in/out and break timestamps are generated exclusively server-side (`datetime.now(UTC)`), never trusted from client clocks.
- Scheduling validation (`app/modules/scheduling/conflicts.py`) uses `zoneinfo.ZoneInfo(business_timezone)` for local day boundaries, overnight/midnight-crossing shift splitting, and UK `Europe/London` BST/GMT DST transitions.

## 4. Concurrency & Data Integrity Controls
- **Duplicate Active Clock-In Prevention**: Partial unique index `uq_attendance_active_employee` (`WHERE clock_out_at IS NULL`) prevents concurrent duplicate clock-ins at the database layer (`IntegrityError` -> `409 ConflictError`).
- **Atomic Leave Approval & Balance Deduction**: `approve_leave_request` performs a conditional `UPDATE leave_requests SET status = 'approved' WHERE id = :id AND status = 'pending'` (`rowcount == 0` -> `409 ConflictError`) and locks `employee_leave_balances` with `SELECT ... FOR UPDATE` on PostgreSQL before deducting `used_amount` and writing `leave_balance_transactions`.
- **Immutable Audit & Correction Trail**: Original clock-in/out timestamps (`original_clock_in_at`, `original_clock_out_at`) are never overwritten; every correction records `AttendanceCorrection` + `AuditLog`.

## 5. Out-of-Scope Boundaries Respected
- No payroll, payslips, HMRC, pensions, tax calculations, biometric/facial recognition, continuous GPS tracking, or external email/SMS delivery were introduced.
