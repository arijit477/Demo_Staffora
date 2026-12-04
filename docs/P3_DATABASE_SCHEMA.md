# Staffora — Phase 3 Database Schema & RLS Design

**Phase:** Phase 3 — Employee Management & HR Compliance  
**Migration:** `0003_phase3_hr_compliance` (extends `0002_harden_rls_policies`)

---

## 1. New Tenant-Scoped Tables

All 11 tables include `id UUID PK`, `business_id UUID NOT NULL` referencing `businesses(id) ON DELETE RESTRICT`, timezone-aware `created_at` / `updated_at` (or `created_at` for immutable history), and `ENABLE` + `FORCE ROW LEVEL SECURITY`.

1. **`employees`**:
   - Personal: `employee_code VARCHAR(24)` (`EMP-<8hex>`, `UNIQUE(business_id, employee_code)`), `first_name`, `last_name`, `preferred_name`, `email`, `phone`, `date_of_birth DATE`, `profile_photo_key`.
   - Address: `address_line_1`, `address_line_2`, `city`, `postcode`, `country` (`GB` default).
   - Emergency contact: `emergency_contact_name`, `emergency_contact_relationship`, `emergency_contact_phone`, `emergency_contact_email`.
   - Linkage & lifecycle: `user_id UUID NULL -> users(id)`, `location_id UUID NULL` (composite FK to `business_locations(id, business_id)`), `manager_employee_id UUID NULL` (self-FK to `employees(id, business_id)`), `status VARCHAR(24)` (`draft`, `active`, `on_leave`, `suspended`, `terminated`, `archived`).
   - `UNIQUE(id, business_id)` for composite tenant FKs.
2. **`employee_employment_details`**:
   - `employee_id UUID` (`UNIQUE(employee_id)` + composite FK `(employee_id, business_id) -> employees(id, business_id)`).
   - `employment_type` (`full_time`, `part_time`, `fixed_term`, `temporary`, `casual`, `zero_hours`), `job_title`, `department`, `location_id` (composite FK), `start_date DATE`, `probation_end_date DATE`, `end_date DATE`, `working_hours_per_week NUMERIC(5,2)`, `working_pattern VARCHAR(120)`, `pay_amount NUMERIC(12,2)`, `pay_frequency` (`hourly`, `weekly`, `monthly`, `annual`), `manager_employee_id`, `employment_status VARCHAR(24)`.
3. **`employee_employment_history`** *(immutable)*:
   - `employee_id`, `changed_by_user_id -> users(id)`, `change_summary VARCHAR(255)`, `snapshot JSONB`, `created_at`.
4. **`employee_contracts`**:
   - `employee_id` (composite FK), `title`, `contract_type` (`permanent`, `fixed_term`, `temporary`, `casual`, `zero_hours`), `contract_reference VARCHAR(40)` (`UNIQUE(business_id, contract_reference)`), `start_date DATE`, `end_date DATE`, `status` (`draft`, `active`, `expired`, `superseded`, `archived`), `current_version INTEGER`, `created_by_user_id`.
   - `UNIQUE(id, business_id)`.
5. **`employee_contract_versions`** *(immutable)*:
   - `contract_id` (composite FK `(contract_id, business_id)`), `version_number INTEGER`, `document_id UUID NULL` (composite FK to `employee_documents(id, business_id)`), `notes`, `created_by_user_id`, `created_at`. `UNIQUE(contract_id, version_number)`.
6. **`employee_documents`**:
   - `employee_id` (composite FK), `category` (`employment_contract`, `right_to_work_evidence`, `visa_immigration_evidence`, `identification`, `qualification_certificate`, `training_certificate`, `emergency_contact_documentation`, `other_hr_document`), `title`, `original_filename`, `storage_key`, `mime_type`, `file_size_bytes BIGINT`, `sha256_checksum VARCHAR(64)`, `issue_date DATE`, `expiry_date DATE`, `current_version INTEGER`, `status` (`active`, `archived`), `uploaded_by_user_id`.
   - `UNIQUE(id, business_id)`.
7. **`employee_document_versions`** *(immutable)*:
   - `document_id` (composite FK `(document_id, business_id)`), `version_number INTEGER`, `original_filename`, `storage_key`, `mime_type`, `file_size_bytes BIGINT`, `sha256_checksum VARCHAR(64)`, `uploaded_by_user_id`, `created_at`. `UNIQUE(document_id, version_number)`.
8. **`employee_right_to_work_records`**:
   - `employee_id` (composite FK), `check_date DATE`, `check_method` (`online_check`, `manual_document_check`, `other`), `outcome` (`recorded_satisfactory`, `further_review_required`, `unable_to_confirm`, `not_yet_checked`), `checked_by_user_id`, `follow_up_date DATE`, `expiry_date DATE`, `evidence_document_id UUID NULL` (composite FK), `notes TEXT`.
   - `UNIQUE(id, business_id)`.
9. **`employee_visa_records`**:
   - `employee_id` (composite FK), `permission_category VARCHAR(80)`, `visa_type VARCHAR(100)`, `issue_date DATE`, `expiry_date DATE NOT NULL`, `review_date DATE`, `supporting_document_id UUID NULL` (composite FK), `status` (`active`, `expired`, `superseded`, `archived`), `notes TEXT`.
   - `UNIQUE(id, business_id)`.
10. **`employee_compliance_history`** *(immutable)*:
    - `employee_id` (composite FK), `record_type` (`right_to_work`, `visa_record`), `record_id UUID`, `action VARCHAR(40)`, `changed_by_user_id`, `summary VARCHAR(255)`, `created_at`.
11. **`compliance_reminders`**:
    - `employee_id` (composite FK), `title VARCHAR(200)`, `reminder_type` (`right_to_work_follow_up`, `visa_expiry`, `contract_expiry`, `document_expiry`, `general_compliance`), `related_entity_type VARCHAR(40)`, `related_entity_id UUID`, `due_date DATE NOT NULL`, `priority` (`low`, `medium`, `high`, `urgent`), `status` (`pending`, `in_progress`, `completed`, `dismissed`), `assigned_to_user_id UUID NULL`, `completed_at TIMESTAMPTZ NULL`, `completed_by_user_id UUID NULL`, `completion_notes TEXT NULL`.

---

## 2. Fail-Closed RLS Policy Pattern

Every table above enables and forces RLS with:
- `SELECT`: `business_id = NULLIF(current_setting('app.current_business_id', true), '')::uuid`
- `INSERT`: `WITH CHECK (business_id = NULLIF(current_setting('app.current_business_id', true), '')::uuid)`
- `UPDATE`: `USING (...) WITH CHECK (...)` on `business_id = app.current_business_id` (omitted on immutable history tables).
- `DELETE`: Not granted on historical/compliance records (archival/status transitions used instead).
