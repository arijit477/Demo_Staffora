# Staffora — Phase 4 Database Schema & RLS Design

**Phase:** Phase 4 — Workforce Management  
**Migration:** `0004_phase4_workforce` (extends `0003_phase3_hr_compliance`)

---

## 1. New Tenant-Scoped Tables

All 11 tables carry `business_id UUID NOT NULL` (`FK -> businesses.id`), composite tenant FKs `(..., business_id)` where referencing `employees` or `business_locations`, timezone-aware timestamps, and `ENABLE` + `FORCE ROW LEVEL SECURITY`.

1. **`workforce_settings`** (`UNIQUE(business_id)`):
   - `default_timezone`, `week_start_day` (`0` Mon–`6` Sun), `max_weekly_hours NUMERIC(5,2)` (default `48.00`), `min_rest_hours_between_shifts NUMERIC(5,2)` (default `11.00`), `max_shift_duration_hours NUMERIC(5,2)` (default `12.00`), `default_break_minutes INTEGER`, `publish_notice_hours INTEGER`, `late_grace_minutes INTEGER` (default `5`), `allow_multiple_breaks BOOLEAN`, `leave_year_start_month SMALLINT`.
2. **`shifts`** (`UNIQUE(id, business_id)`):
   - `location_id`, `employee_id` (nullable until assigned), `shift_type` (`regular`, `opening`, `closing`, `split`, `custom`), `role_label`, `starts_at TIMESTAMPTZ`, `ends_at TIMESTAMPTZ`, `break_minutes INTEGER`, `status` (`draft`, `published`, `confirmed`, `in_progress`, `completed`, `cancelled`, `missed`), `notes`, `created_by_user_id`, `published_at`. `CHECK(ends_at > starts_at)`.
3. **`employee_availability`**:
   - `employee_id`, `day_of_week SMALLINT` (`0..6` or null for specific date override), `specific_date DATE`, `is_available BOOLEAN`, `preferred_start_time TIME`, `preferred_end_time TIME`, `effective_from DATE`, `effective_to DATE`, `notes`.
4. **`attendance_sessions`** (`UNIQUE(id, business_id)`):
   - `employee_id`, `location_id`, `shift_id` (nullable), `clock_in_at TIMESTAMPTZ`, `clock_out_at TIMESTAMPTZ`, `original_clock_in_at TIMESTAMPTZ`, `original_clock_out_at TIMESTAMPTZ`, `status` (`not_started`, `present`, `late`, `on_break`, `completed`, `absent`, `incomplete`, `pending_review`), `notes`.
   - Partial unique index: `uq_attendance_active_employee` on `(business_id, employee_id) WHERE clock_out_at IS NULL`.
5. **`attendance_breaks`**:
   - `attendance_session_id`, `started_at TIMESTAMPTZ`, `ended_at TIMESTAMPTZ`, `original_started_at TIMESTAMPTZ`, `original_ended_at TIMESTAMPTZ`, `is_paid BOOLEAN`.
6. **`attendance_corrections`** *(immutable)*:
   - `attendance_session_id`, `break_id` (nullable), `field_name`, `original_value`, `corrected_value`, `reason`, `corrected_by_user_id`, `created_at`.
7. **`leave_types`** (`UNIQUE(id, business_id)`, `UNIQUE(business_id, code)`):
   - `code`, `name`, `is_paid BOOLEAN`, `deducts_balance BOOLEAN`, `is_active BOOLEAN`.
8. **`leave_requests`** (`UNIQUE(id, business_id)`):
   - `employee_id`, `leave_type_id`, `start_date DATE`, `end_date DATE`, `is_partial_day BOOLEAN`, `total_days NUMERIC(5,2)`, `reason`, `status` (`draft`, `pending`, `approved`, `rejected`, `cancelled`), `reviewed_by_user_id`, `reviewed_at`.
9. **`leave_decisions`** *(immutable)*:
   - `leave_request_id`, `decision` (`approved`, `rejected`, `cancelled`), `decision_notes`, `decided_by_user_id`, `created_at`.
10. **`employee_leave_balances`** (`UNIQUE(business_id, employee_id, leave_type_id, leave_year)`):
    - `employee_id`, `leave_type_id`, `leave_year INTEGER`, `unit` (`days`/`hours`), `entitled_amount NUMERIC(6,2)`, `carried_over_amount NUMERIC(6,2)`, `used_amount NUMERIC(6,2)`.
11. **`leave_balance_transactions`** *(immutable)*:
    - `leave_balance_id`, `leave_request_id` (nullable), `delta_amount NUMERIC(6,2)`, `reason`, `created_by_user_id`, `created_at`.
