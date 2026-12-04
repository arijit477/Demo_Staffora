# Staffora — Phase 3 Security Review

**Phase:** Phase 3 — Employee Management & HR Compliance  
**Date:** 2026-12-04

---

## 1. Multi-Tenant & PostgreSQL RLS Controls
- All 11 new Phase 3 tables (`employees`, `employee_employment_details`, `employee_employment_history`, `employee_documents`, `employee_document_versions`, `employee_contracts`, `employee_contract_versions`, `employee_right_to_work_records`, `employee_visa_records`, `employee_compliance_history`, `compliance_reminders`) enforce `ENABLE` + `FORCE ROW LEVEL SECURITY` using `business_id = NULLIF(current_setting('app.current_business_id', true), '')::uuid`.
- Composite foreign keys (`UNIQUE(id, business_id)` on parent tables) prevent cross-tenant child linkage at the PostgreSQL constraint layer.
- Verified live on Neon PostgreSQL 18.7 under `staffora_app` (`NOSUPERUSER NOBYPASSRLS`).

## 2. RBAC & Salary Privacy
- Salary/pay fields (`pay_amount`, `pay_frequency`) are gated behind `employee.salary.read` and `employee.salary.update`.
- `manager` role receives `employee.read` / `employee.update` but **not** `employee.salary.*`, and `GET /employees/{id}/employment` returns `pay_amount: null, salary_restricted: true` for Managers.
- `employee` role cannot list directory or view other employees' records (`403 Forbidden`), and can only view own linked records via `/employees/me` or own-record checks.
- `super_admin` has no tenant HR or document access.

## 3. Private Document Storage & Upload Security
- Uploads validate max size (`10 MB`), extension allowlist, magic-byte file signature (`%PDF`, PNG, JPEG, DOCX `PK`, valid UTF-8 `.txt`), and claimed MIME consistency.
- Files are stored outside web roots (`backend/storage/`) with unguessable UUID keys; path traversal is rejected by `_resolve_safe_path()`.
- Downloads stream only after verifying authentication, active business, permission, employee/document ownership, and `status == "active"`, with `X-Content-Type-Options: nosniff` and `Cache-Control: no-store`, and emit `document.downloaded` audit events.
- **Production Readiness Note**: `LocalPrivateStorage` is used for local dev and automated tests; production deployment requires swapping in an AWS S3 `StorageBackend` implementation with KMS encryption and IAM least privilege.

## 4. Legal & UK GDPR Disclaimers
- Right-to-Work records include explicit non-legal-determination disclaimers (`does not constitute legal Home Office verification`).
- No sensitive document contents, passwords, or tokens are written to `audit_logs` or application logs.
