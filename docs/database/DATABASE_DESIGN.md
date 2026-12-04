# Staffora — Database Architecture & Design Specification

**Document Status:** Phase 1 Database Design  
**Database Provider:** Neon Serverless PostgreSQL (PostgreSQL 16+)  
**ORM & Migrations:** SQLAlchemy 2.0 (async `asyncpg`) + Alembic  
**Note:** No production database is provisioned and no production Alembic migrations are generated in Phase 1.

---

## 1. Database Overview

Staffora uses a **shared-database, shared-schema multi-tenant** PostgreSQL architecture on **Neon Serverless PostgreSQL**. Every tenant-owned record carries a non-null `business_id` (`UUID`) and is protected at the database engine level by **fail-closed PostgreSQL Row-Level Security (RLS)** using the transaction-scoped setting `app.current_business_id`.

---

## 2. Entity Catalogue

All 24 MVP entities are grouped by domain below. Standard audit timestamps (`created_at TIMESTAMPTZ NOT NULL DEFAULT now()`, `updated_at TIMESTAMPTZ NOT NULL DEFAULT now()`) apply to all mutable tables.

### 2.1 Identity and Tenancy

| Table | PK | Key Columns & Types | FKs | Constraints & Indexes | Tenant Ownership & Deletion |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `businesses` | `id UUID` | `name VARCHAR(160) NOT NULL`, `slug VARCHAR(100) NOT NULL`, `sector VARCHAR(60) NOT NULL`, `company_number VARCHAR(20) NULL`, `status VARCHAR(30) NOT NULL`, `holiday_year_start_month SMALLINT NOT NULL DEFAULT 4` | None | `UNIQUE(slug)`, `CHECK(status IN ('trialing','active','suspended','archived'))`, `CHECK(holiday_year_start_month BETWEEN 1 AND 12)` | Root tenant entity. Soft-archive (`archived`); `RESTRICT` delete. |
| `business_locations` | `id UUID` | `business_id UUID NOT NULL`, `name VARCHAR(120) NOT NULL`, `address_line_1 VARCHAR(200) NOT NULL`, `city VARCHAR(80) NOT NULL`, `postcode VARCHAR(16) NOT NULL`, `is_active BOOLEAN NOT NULL DEFAULT true` | `business_id -> businesses(id)` | `UNIQUE(business_id, name)`, `UNIQUE(id, business_id)` (for composite tenant FKs), `INDEX(business_id)` | Tenant-owned (`business_id`). Deactivate via `is_active`; `RESTRICT` if referenced by shifts/employees. |
| `users` | `id UUID` | `email VARCHAR(255) NOT NULL`, `password_hash VARCHAR(255) NOT NULL`, `full_name VARCHAR(160) NOT NULL`, `is_platform_admin BOOLEAN NOT NULL DEFAULT false`, `is_active BOOLEAN NOT NULL DEFAULT true`, `last_login_at TIMESTAMPTZ NULL` | None | `UNIQUE(email)` (case-insensitive functional index `LOWER(email)`), `INDEX(is_active)` | Platform identity. Soft-deactivate (`is_active=false`); `RESTRICT` delete to preserve audit integrity. |
| `roles` | `id UUID` | `code VARCHAR(50) NOT NULL`, `name VARCHAR(80) NOT NULL`, `scope VARCHAR(20) NOT NULL` | None | `UNIQUE(code)`, `CHECK(scope IN ('platform','tenant'))` | System reference table (`super_admin`, `business_admin`, `manager`, `employee`). |
| `permissions` | `id UUID` | `code VARCHAR(80) NOT NULL`, `module VARCHAR(50) NOT NULL`, `description VARCHAR(255) NOT NULL` | None | `UNIQUE(code)`, `INDEX(module)` | System reference table. |
| `role_permissions` | `(role_id, permission_id)` | `role_id UUID NOT NULL`, `permission_id UUID NOT NULL` | `role_id -> roles(id)`, `permission_id -> permissions(id)` | Composite PK `(role_id, permission_id)` | System reference mapping. `CASCADE` on role/permission removal. |
| `user_business_memberships` | `id UUID` | `user_id UUID NOT NULL`, `business_id UUID NOT NULL`, `role_id UUID NOT NULL`, `status VARCHAR(30) NOT NULL`, `invited_at TIMESTAMPTZ NULL`, `joined_at TIMESTAMPTZ NULL` | `user_id -> users(id)`, `business_id -> businesses(id)`, `role_id -> roles(id)` | `UNIQUE(user_id, business_id)`, `CHECK(status IN ('invited','active','suspended','revoked'))`, `INDEX(business_id, status)` | Bridges identity to tenant. Source of truth for active `business_id` resolution. `RESTRICT` delete. |

### 2.2 Employee Management

| Table | PK | Key Columns & Types | FKs | Constraints & Indexes | Tenant Ownership & Deletion |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `employees` | `id UUID` | `business_id UUID NOT NULL`, `primary_location_id UUID NULL`, `user_id UUID NULL`, `employee_code VARCHAR(40) NOT NULL`, `first_name VARCHAR(80) NOT NULL`, `last_name VARCHAR(80) NOT NULL`, `work_email VARCHAR(255) NULL`, `phone VARCHAR(30) NULL`, `emergency_contact_name VARCHAR(120) NULL`, `emergency_contact_phone VARCHAR(30) NULL`, `status VARCHAR(30) NOT NULL` | `business_id -> businesses(id)`, `(primary_location_id, business_id) -> business_locations(id, business_id)`, `user_id -> users(id)` | `UNIQUE(business_id, employee_code)`, `UNIQUE(id, business_id)`, `CHECK(status IN ('invited','active','on_leave','terminated'))`, `INDEX(business_id, status)` | Tenant-owned. **Never cascade-delete**; retain terminated records per UK statutory rules, anonymise on verified erasure request. |
| `employment_details` | `id UUID` | `business_id UUID NOT NULL`, `employee_id UUID NOT NULL`, `job_title VARCHAR(120) NOT NULL`, `department VARCHAR(80) NULL`, `contract_type VARCHAR(30) NOT NULL`, `contracted_weekly_hours NUMERIC(5,2) NULL`, `start_date DATE NOT NULL`, `end_date DATE NULL` | `(employee_id, business_id) -> employees(id, business_id)` | `UNIQUE(employee_id)`, `CHECK(contract_type IN ('full_time','part_time','zero_hours','casual','fixed_term'))`, `CHECK(end_date IS NULL OR end_date >= start_date)` | Tenant-owned. `RESTRICT` delete. |
| `employment_contracts` | `id UUID` | `business_id UUID NOT NULL`, `employee_id UUID NOT NULL`, `title VARCHAR(160) NOT NULL`, `version INTEGER NOT NULL DEFAULT 1`, `storage_key VARCHAR(512) NOT NULL`, `status VARCHAR(30) NOT NULL`, `issued_at TIMESTAMPTZ NOT NULL`, `acknowledged_at TIMESTAMPTZ NULL`, `acknowledged_by_user_id UUID NULL` | `(employee_id, business_id) -> employees(id, business_id)`, `acknowledged_by_user_id -> users(id)` | `CHECK(status IN ('draft','issued','acknowledged','superseded'))`, `INDEX(business_id, employee_id)` | Tenant-owned. Immutable once acknowledged; `RESTRICT` delete. |
| `employee_documents` | `id UUID` | `business_id UUID NOT NULL`, `employee_id UUID NOT NULL`, `category VARCHAR(50) NOT NULL`, `title VARCHAR(160) NOT NULL`, `storage_key VARCHAR(512) NOT NULL`, `mime_type VARCHAR(100) NOT NULL`, `size_bytes BIGINT NOT NULL`, `expires_on DATE NULL`, `uploaded_by_user_id UUID NOT NULL`, `is_archived BOOLEAN NOT NULL DEFAULT false` | `(employee_id, business_id) -> employees(id, business_id)`, `uploaded_by_user_id -> users(id)` | `CHECK(category IN ('contract','policy','training','id_evidence','other'))`, `CHECK(size_bytes > 0)`, `INDEX(business_id, employee_id, category)`, `INDEX(business_id, expires_on)` | Tenant-owned. Private S3 object key only. Soft-archive; `RESTRICT` delete. |

### 2.3 Compliance

| Table | PK | Key Columns & Types | FKs | Constraints & Indexes | Tenant Ownership & Deletion |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `right_to_work_checks` | `id UUID` | `business_id UUID NOT NULL`, `employee_id UUID NOT NULL`, `check_method VARCHAR(40) NOT NULL`, `outcome VARCHAR(30) NOT NULL`, `checked_on DATE NOT NULL`, `follow_up_due_on DATE NULL`, `checked_by_user_id UUID NOT NULL`, `evidence_document_id UUID NULL`, `notes TEXT NULL` | `(employee_id, business_id) -> employees(id, business_id)`, `checked_by_user_id -> users(id)`, `evidence_document_id -> employee_documents(id)` | `CHECK(check_method IN ('uk_irish_passport','home_office_share_code','idsp_digital','ecs_employer_check'))`, `CHECK(outcome IN ('verified','pending','expired','failed'))`, `INDEX(business_id, employee_id)`, `INDEX(business_id, follow_up_due_on)` | Tenant-owned. **UK statutory retention: minimum 2 years post-employment**. `RESTRICT` delete; append-only history preferred. |
| `visa_records` | `id UUID` | `business_id UUID NOT NULL`, `employee_id UUID NOT NULL`, `visa_type VARCHAR(80) NOT NULL`, `issue_date DATE NULL`, `expiry_date DATE NOT NULL`, `max_weekly_hours NUMERIC(5,2) NULL`, `is_current BOOLEAN NOT NULL DEFAULT true`, `notes TEXT NULL` | `(employee_id, business_id) -> employees(id, business_id)` | `CHECK(max_weekly_hours IS NULL OR max_weekly_hours > 0)`, `INDEX(business_id, expiry_date)`, `INDEX(business_id, employee_id, is_current)` | Tenant-owned. `RESTRICT` delete (retain for compliance audit). |
| `compliance_reminders` | `id UUID` | `business_id UUID NOT NULL`, `employee_id UUID NOT NULL`, `reminder_type VARCHAR(40) NOT NULL`, `source_entity_id UUID NOT NULL`, `due_date DATE NOT NULL`, `trigger_threshold_days INTEGER NOT NULL`, `status VARCHAR(30) NOT NULL`, `sent_at TIMESTAMPTZ NULL` | `(employee_id, business_id) -> employees(id, business_id)` | `CHECK(reminder_type IN ('visa_expiry','rtw_follow_up','document_expiry'))`, `CHECK(status IN ('pending','sent','acknowledged','dismissed'))`, `UNIQUE(business_id, source_entity_id, trigger_threshold_days)`, `INDEX(business_id, status, due_date)` | Tenant-owned. Deduplicated per threshold; `RESTRICT` delete. |

### 2.4 Workforce Management

| Table | PK | Key Columns & Types | FKs | Constraints & Indexes | Tenant Ownership & Deletion |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `shifts` | `id UUID` | `business_id UUID NOT NULL`, `location_id UUID NOT NULL`, `employee_id UUID NULL`, `role_label VARCHAR(80) NOT NULL`, `starts_at TIMESTAMPTZ NOT NULL`, `ends_at TIMESTAMPTZ NOT NULL`, `status VARCHAR(30) NOT NULL`, `notes VARCHAR(500) NULL` | `business_id -> businesses(id)`, `(location_id, business_id) -> business_locations(id, business_id)`, `(employee_id, business_id) -> employees(id, business_id)` | `CHECK(ends_at > starts_at)`, `CHECK(status IN ('draft','published','completed','cancelled'))`, `INDEX(business_id, location_id, starts_at)`, `INDEX(business_id, employee_id, starts_at)` | Tenant-owned. Cancel via `status='cancelled'` once published. |
| `attendance_records` | `id UUID` | `business_id UUID NOT NULL`, `employee_id UUID NOT NULL`, `shift_id UUID NULL`, `clock_in_at TIMESTAMPTZ NOT NULL`, `clock_out_at TIMESTAMPTZ NULL`, `approval_status VARCHAR(30) NOT NULL`, `approved_by_user_id UUID NULL`, `approved_at TIMESTAMPTZ NULL` | `(employee_id, business_id) -> employees(id, business_id)`, `(shift_id, business_id) -> shifts(id, business_id)`, `approved_by_user_id -> users(id)` | `CHECK(clock_out_at IS NULL OR clock_out_at >= clock_in_at)`, `CHECK(approval_status IN ('pending','approved','rejected','adjusted'))`, `INDEX(business_id, employee_id, clock_in_at)` | Tenant-owned. Retain 6 years for UK payroll/WTR compliance; `RESTRICT` delete. |
| `break_records` | `id UUID` | `business_id UUID NOT NULL`, `attendance_record_id UUID NOT NULL`, `started_at TIMESTAMPTZ NOT NULL`, `ended_at TIMESTAMPTZ NULL`, `is_paid BOOLEAN NOT NULL DEFAULT false` | `(attendance_record_id, business_id) -> attendance_records(id, business_id)` | `CHECK(ended_at IS NULL OR ended_at >= started_at)`, `INDEX(business_id, attendance_record_id)` | Tenant-owned. `RESTRICT` delete with parent attendance. |
| `leave_requests` | `id UUID` | `business_id UUID NOT NULL`, `employee_id UUID NOT NULL`, `leave_type VARCHAR(30) NOT NULL`, `start_date DATE NOT NULL`, `end_date DATE NOT NULL`, `total_days NUMERIC(5,2) NOT NULL`, `status VARCHAR(30) NOT NULL`, `reviewed_by_user_id UUID NULL`, `reviewed_at TIMESTAMPTZ NULL`, `reason VARCHAR(500) NULL` | `(employee_id, business_id) -> employees(id, business_id)`, `reviewed_by_user_id -> users(id)` | `CHECK(end_date >= start_date)`, `CHECK(total_days > 0)`, `CHECK(leave_type IN ('annual','sick','unpaid','parental','other'))`, `CHECK(status IN ('pending','approved','rejected','cancelled'))`, `INDEX(business_id, employee_id, start_date)` | Tenant-owned. `RESTRICT` delete. |
| `leave_balances` | `id UUID` | `business_id UUID NOT NULL`, `employee_id UUID NOT NULL`, `leave_year INTEGER NOT NULL`, `entitled_days NUMERIC(5,2) NOT NULL`, `carried_over_days NUMERIC(5,2) NOT NULL DEFAULT 0`, `used_days NUMERIC(5,2) NOT NULL DEFAULT 0` | `(employee_id, business_id) -> employees(id, business_id)` | `UNIQUE(business_id, employee_id, leave_year)`, `CHECK(entitled_days >= 0 AND used_days >= 0)` | Tenant-owned. `RESTRICT` delete. |

### 2.5 Billing

| Table | PK | Key Columns & Types | FKs | Constraints & Indexes | Tenant Ownership & Deletion |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `subscription_plans` | `id UUID` | `code VARCHAR(40) NOT NULL`, `name VARCHAR(80) NOT NULL`, `price_pence_monthly INTEGER NOT NULL`, `max_employees INTEGER NOT NULL`, `max_locations INTEGER NOT NULL`, `is_active BOOLEAN NOT NULL DEFAULT true` | None | `UNIQUE(code)`, `CHECK(price_pence_monthly >= 0)`, `CHECK(max_employees > 0)` | Platform catalogue. Deactivate via `is_active=false`; `RESTRICT` delete. |
| `subscriptions` | `id UUID` | `business_id UUID NOT NULL`, `plan_id UUID NOT NULL`, `external_customer_id VARCHAR(120) NULL`, `external_subscription_id VARCHAR(120) NULL`, `status VARCHAR(30) NOT NULL`, `current_period_start TIMESTAMPTZ NOT NULL`, `current_period_end TIMESTAMPTZ NOT NULL` | `business_id -> businesses(id)`, `plan_id -> subscription_plans(id)` | `UNIQUE(business_id)` (one active/current subscription record per business), `CHECK(status IN ('trialing','active','past_due','canceled','incomplete'))`, `INDEX(status, current_period_end)` | Tenant-linked (`business_id`). Readable by Business Admin & Super Admin. `RESTRICT` delete. |
| `payment_records` | `id UUID` | `business_id UUID NOT NULL`, `subscription_id UUID NOT NULL`, `external_invoice_id VARCHAR(120) NULL`, `amount_pence INTEGER NOT NULL`, `currency VARCHAR(3) NOT NULL DEFAULT 'GBP'`, `status VARCHAR(30) NOT NULL`, `paid_at TIMESTAMPTZ NULL` | `business_id -> businesses(id)`, `subscription_id -> subscriptions(id)` | `CHECK(amount_pence >= 0)`, `CHECK(status IN ('pending','paid','failed','refunded'))`, `INDEX(business_id, paid_at)` | Tenant-linked financial ledger. Immutable; `RESTRICT` delete (UK 6-year financial retention). |

### 2.6 Platform Operations

| Table | PK | Key Columns & Types | FKs | Constraints & Indexes | Tenant Ownership & Deletion |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `notification_logs` | `id UUID` | `business_id UUID NULL`, `user_id UUID NOT NULL`, `channel VARCHAR(20) NOT NULL`, `template_code VARCHAR(80) NOT NULL`, `status VARCHAR(30) NOT NULL`, `sent_at TIMESTAMPTZ NULL`, `error_code VARCHAR(80) NULL` | `business_id -> businesses(id)`, `user_id -> users(id)` | `CHECK(channel IN ('in_app','email','sms'))`, `CHECK(status IN ('queued','sent','failed','read'))`, `INDEX(business_id, user_id, created_at)` | Tenant-scoped when `business_id` is set. No PII body stored in log table. |
| `audit_logs` | `id UUID` | `business_id UUID NULL`, `actor_user_id UUID NULL`, `action VARCHAR(80) NOT NULL`, `entity_type VARCHAR(60) NOT NULL`, `entity_id UUID NULL`, `request_id UUID NULL`, `ip_hash VARCHAR(64) NULL`, `metadata JSONB NOT NULL DEFAULT '{}'` | `business_id -> businesses(id)`, `actor_user_id -> users(id)` | `INDEX(business_id, created_at DESC)`, `INDEX(entity_type, entity_id)`, `INDEX(actor_user_id, created_at DESC)` | Append-only immutable table. `REVOKE UPDATE, DELETE` from application role. |

---

## 3. Relationships Summary

- **Tenancy**: `businesses` is the root. `user_business_memberships` links `users` to `businesses` with a `role_id` (`roles` -> `role_permissions` -> `permissions`).
- **Employees & Compliance**: Each `employee` belongs to one `business`, optionally linked to a `user` (for Employee Portal login) and `business_locations`. `employment_details` is 1:1 with `employees`; `employment_contracts`, `employee_documents`, `right_to_work_checks`, `visa_records`, and `compliance_reminders` are 1:N with `employees`.
- **Workforce**: `shifts` link `business_locations` and `employees`. `attendance_records` link `employees` (and optionally `shifts`) with `break_records` as 1:N children. `leave_requests` and `leave_balances` are 1:N per employee.
- **Billing & Ops**: `businesses` has a `subscriptions` record referencing `subscription_plans`, with 1:N `payment_records`. `audit_logs` and `notification_logs` record platform and tenant activity.

---

## 4. Column & Data-Type Decisions

- **Primary Keys**: `UUID` (`gen_random_uuid()` / application UUIDv4 or time-ordered UUIDv7) prevents enumerable IDs across tenants.
- **Timestamps**: `TIMESTAMPTZ` everywhere for UTC storage and UK BST/GMT correctness. Calendar dates (birth/hire/visa expiry/leave dates) use `DATE`.
- **Monetary Values**: Stored as integer minor units (`price_pence_monthly`, `amount_pence` in GBP) to avoid floating-point rounding errors.
- **Enums**: Implemented as `VARCHAR` + `CHECK` constraints rather than PostgreSQL `ENUM` types so adding enum values in Alembic does not require `ALTER TYPE` lock gymnastics.

---

## 5. Tenant Isolation Strategy

1. **Composite Tenant-Aware Foreign Keys**: Tenant-owned parent tables (`business_locations`, `employees`, `shifts`, `attendance_records`) define `UNIQUE(id, business_id)`. Child tables reference `(parent_id, business_id)` so PostgreSQL itself rejects any cross-tenant child row—even if application code has a bug.
2. **Tenant-Scoped Uniques**: `employee_code`, location `name`, and `compliance_reminders` uniqueness are scoped by `business_id`.
3. **Zero Trust for Client Tenant IDs**: The backend never trusts a `business_id` in a request body or query string alone; it resolves `business_id` from the authenticated user's verified `user_business_memberships` record.

---

## 6. PostgreSQL Row-Level Security (RLS) Design

### 6.1 Fail-Closed Policy Pattern
Every tenant-owned table enables and forces RLS:
```sql
ALTER TABLE employees ENABLE ROW LEVEL SECURITY;
ALTER TABLE employees FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation_employees ON employees
    USING (business_id = NULLIF(current_setting('app.current_business_id', true), '')::uuid)
    WITH CHECK (business_id = NULLIF(current_setting('app.current_business_id', true), '')::uuid);
```
- **Missing Context Behaviour**: If `app.current_business_id` is unset or `''`, `NULLIF(..., '')::uuid` returns `NULL`. In SQL three-valued logic, `business_id = NULL` evaluates to `UNKNOWN` (false), returning **0 rows** on `SELECT` and rejecting `INSERT`/`UPDATE`/`DELETE`.

### 6.2 Transaction-Scoped Context & Neon Pooled Connections
- Neon's pooled endpoint uses **PgBouncer in transaction pooling mode**. Persistent `SET app.current_business_id = ...` would leak across requests sharing a backend connection!
- Therefore, Staffora **must** set tenant context strictly inside an explicit transaction using:
  ```sql
  SELECT set_config('app.current_business_id', :business_id, true);
  ```
  where `is_local = true` (`SET LOCAL` semantics). PostgreSQL automatically clears the setting when the transaction commits or rolls back, eliminating pool leakage.
- Additionally, `asyncpg` on Neon pooled connections must set `statement_cache_size=0` to avoid PgBouncer prepared-statement conflicts.

### 6.3 Background Jobs & Role Separation
- **Background Workers**: Must resolve the target `business_id` from the job payload/schedule, open a transaction, call `set_config('app.current_business_id', business_id, true)`, and execute through the Service/Repository layer.
- **Role Separation**:
  - `staffora_migrator` (owner / DDL role): Used **only** by Alembic via Neon's **direct** endpoint.
  - `staffora_app` (runtime role): `NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS`. Used by FastAPI and workers via Neon's **pooled** endpoint. Cannot bypass RLS.

---

## 7. Indexing Strategy

- Leading `business_id` on all tenant-scoped composite indexes (e.g., `(business_id, status)`, `(business_id, expiry_date)`, `(business_id, location_id, starts_at)`) so index scans stay within a single tenant's B-tree slice.
- Functional case-insensitive unique index on `users(LOWER(email))`.
- Descending timestamp index on `audit_logs(business_id, created_at DESC)` for fast audit pagination.

---

## 8. Data Retention & Deletion Considerations

- **No Blind Cascades**: Sensitive compliance, employment, attendance, and financial tables use `ON DELETE RESTRICT`.
- **UK Statutory Alignment**:
  - `right_to_work_checks` & supporting `employee_documents`: Retained for at least **2 years** after employment ends (Home Office statutory excuse requirement).
  - `attendance_records` & `payment_records`: Retained for **6 years** (HMRC / Working Time Regulations / financial record keeping).
- **GDPR Erasure**: Handled via controlled anonymisation workflows once statutory retention periods expire, never ad-hoc `DELETE CASCADE`.

---

## 9. Migration Strategy

- Alembic manages all DDL and RLS policies under `backend/alembic/versions/` using Neon's **direct (unpooled)** connection string (`DATABASE_DIRECT_URL`).
- Every migration is tested against an ephemeral **Neon dev/CI branch** before applying to production.
- No production Alembic migrations are generated or executed in Phase 1.

---

## 10. Security Considerations

- **No Raw Document Blobs**: Only S3 `storage_key` references are stored; buckets are private and served via short-lived pre-signed URLs.
- **Audit Immutability**: `audit_logs` revokes `UPDATE` and `DELETE` from `staffora_app`.
- **Legal & Compliance Disclaimers**:
  - UK GDPR compliance requires organisational, contractual, and operational controls alongside technical database controls.
  - Recording a Right-to-Work check or visa record in Staffora does **not** constitute legal verification of an employee's eligibility to work.

---

## 11. Open Technical Decisions

1. **UUIDv4 vs. UUIDv7**: Evaluate PostgreSQL 17/extension or Python `uuid6` for time-ordered UUIDv7 PKs to reduce B-tree page fragmentation on `audit_logs` and `attendance_records`.
2. **Audit Log Partitioning**: Plan monthly range partitioning on `audit_logs(created_at)` once tenant volume exceeds ~10M rows.
3. **Break-Glass Support Access Policy**: Finalise whether temporary Super Admin support access uses a dedicated `support_access_grants` table with time-bound expiry in Phase 2.
