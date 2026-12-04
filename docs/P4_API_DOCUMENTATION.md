# Staffora Phase 4 — Workforce Management API Documentation

All endpoints live under `/api/v1/`, require an authenticated JWT Bearer token, and enforce tenant isolation via `TenantContext` (`business_id`) and PostgreSQL Row-Level Security (RLS).

---

## 1. Workforce Settings & Scheduling

### Workforce Settings
| Method | Path | Permission | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/workforce/settings` | `schedule.read` or `attendance.clock` or `leave.request` | Get tenant workforce settings (creates defaults on first access: `Europe/London`, `week_start_day=0`, `max_weekly_hours=48`, `min_rest_hours_between_shifts=11`, `late_grace_minutes=10`, `leave_year_start_month=1`). |
| `PATCH` | `/api/v1/workforce/settings` | `schedule.update` | Update tenant workforce settings (`default_timezone`, `week_start_day`, `max_weekly_hours`, `min_rest_hours_between_shifts`, `max_shift_duration_hours`, `default_break_minutes`, `publish_notice_hours`, `late_grace_minutes`, `allow_multiple_breaks`, `leave_year_start_month`). Audited. |

### Shifts & Weekly Schedule
| Method | Path | Permission | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/shifts/week?week_start=YYYY-MM-DD` | `schedule.read` or `attendance.clock` | Fetch weekly schedule. Users without `schedule.read` only see their own `published`/`completed` shifts. Optional filters: `employee_id`, `location_id`. |
| `POST` | `/api/v1/shifts` | `schedule.create` | Create a shift (`draft` by default). Runs overlap, approved-leave, availability, and rest/weekly-hour warnings. Hard blocks overlapping shifts and approved leave; soft warnings require `acknowledge_warnings=true`. Audited. |
| `PATCH` | `/api/v1/shifts/{shift_id}` | `schedule.update` | Update shift details, times, break, or assignment (`schedule.assign` required when changing `employee_id`). Audited. |
| `POST` | `/api/v1/shifts/{shift_id}/publish` | `schedule.publish` | Transition a `draft` shift to `published` and stamp `published_at`. Audited. |
| `POST` | `/api/v1/shifts/{shift_id}/cancel` | `schedule.update` | Cancel a non-completed shift. Audited. |

### Employee Availability
| Method | Path | Permission | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/availability` | `schedule.read` or `attendance.clock` | List availability preferences. Employees without `schedule.read` see only their own records. |
| `POST` | `/api/v1/availability` | `schedule.update` or `attendance.clock` | Create recurring (`day_of_week`) or date-specific (`specific_date`) availability. Employees can only manage their own availability. |
| `DELETE` | `/api/v1/availability/{availability_id}` | `schedule.update` or `attendance.clock` | Remove an availability record. |

---

## 2. Attendance Management

| Method | Path | Permission | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/attendance/clock-in` | `attendance.clock` | Server-timestamped clock-in (`UTC`). Enforces single active session via partial unique index (`uq_attendance_active_employee`). Classifies `on_time` vs `late` using tenant `late_grace_minutes`. Audited. |
| `POST` | `/api/v1/attendance/clock-out` | `attendance.clock` | Server-timestamped clock-out. Blocks clock-out if a break is still open (`422`). Audited. |
| `POST` | `/api/v1/attendance/break-start` | `attendance.clock` | Start a break on the active attendance session. Respects `allow_multiple_breaks`. |
| `POST` | `/api/v1/attendance/break-end` | `attendance.clock` | End the open break on the active attendance session. |
| `GET` | `/api/v1/attendance/me` | `attendance.clock` | List the authenticated employee's attendance sessions, breaks, and correction history. |
| `GET` | `/api/v1/attendance` | `attendance.read` | List team attendance sessions with optional `employee_id`, `status`, `date_from`, `date_to` filters. |
| `GET` | `/api/v1/attendance/dashboard` | `attendance.read` | Real-time attendance summary (`scheduled_today`, `clocked_in`, `on_break`, `late_arrivals`, `missing_clock_ins`, `completed_shifts`, `incomplete_records`, `pending_review`). |
| `POST` | `/api/v1/attendance/{attendance_id}/corrections` | `attendance.correct` | Correct `clock_in_at`, `clock_out_at`, or `status` with a mandatory `reason`. Self-correction is blocked (`403`). Original timestamps are preserved; immutable `AttendanceCorrection` + `AuditLog` entries are recorded. |

---

## 3. Leave Management

| Method | Path | Permission | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/leave/types` | `leave.read` or `leave.request` | List tenant leave types (auto-seeds standard UK defaults on first access: Annual Leave, Sick Leave, Unpaid Leave, Parental Leave, Compassionate Leave). |
| `POST` | `/api/v1/leave/types` | `leave.manage` | Create a custom leave type. Audited. |
| `GET` | `/api/v1/leave/requests` | `leave.read` or `leave.request` | List leave requests. Employees without `leave.read` see only their own requests; `reason` is hidden from unauthorized viewers. |
| `GET` | `/api/v1/leave/requests/{request_id}` | `leave.read` or `leave.request` | Get leave request detail including `LeaveDecision` history. |
| `POST` | `/api/v1/leave/requests` | `leave.request` | Submit a leave request. Checks for overlapping `pending`/`approved` leave and sufficient balance if `deducts_balance=true`. Audited. |
| `POST` | `/api/v1/leave/requests/{request_id}/approve` | `leave.approve` | Atomically approve a `pending` request (`WHERE status = 'pending'`), block self-approval (`403`), lock and deduct `EmployeeLeaveBalance` (`FOR UPDATE` on PostgreSQL), and insert `LeaveBalanceTransaction` + `LeaveDecision` + `AuditLog`. |
| `POST` | `/api/v1/leave/requests/{request_id}/reject` | `leave.approve` | Atomically reject a `pending` request and record `LeaveDecision` + `AuditLog`. |
| `POST` | `/api/v1/leave/requests/{request_id}/cancel` | `leave.request` or `leave.manage` | Cancel a `draft` or `pending` request. Audited. |
| `GET` | `/api/v1/leave/balances` | `leave.balance.read` or `leave.request` | List employee leave balances with computed `pending_amount` and `remaining_amount`. |
| `POST` | `/api/v1/leave/balances` | `leave.balance.manage` | Set or adjust an employee's leave balance for a leave year (`LeaveBalanceTransaction` + `AuditLog`). |
| `GET` | `/api/v1/leave/calendar` | `leave.read` | Team leave calendar for a date range (`start_date`, `end_date`). |
| `GET` | `/api/v1/leave/overview` | `leave.read` | Leave overview counters (`pending_requests`, `approved_today`, `upcoming_approved`). |
