# Staffora P6 — PostgreSQL RLS Verification Matrix

Verified against live **Neon PostgreSQL** under restricted role `staffora_app` (`NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS`) with `pool_size=1` connection reuse in `backend/tests/test_rls_postgres.py`.

| Classification | Tables | RLS + FORCE | Verified Isolation |
| :--- | :--- | :--- | :--- |
| Global Reference | `roles`, `permissions`, `role_permissions`, `subscription_plans`, `notification_templates` | N/A | Read-only reference data (`SELECT` grant only). |
| Auth Infrastructure | `users`, `user_sessions`, `refresh_tokens` | App-scoped | Scoped to authenticated `user_id`. |
| Tenant-Scoped (Ph 2) | `businesses`, `business_locations`, `user_business_memberships`, `audit_logs` | Yes | Cross-tenant read/insert/update/delete blocked; fail-closed without context; no pool leak. |
| Tenant-Scoped (Ph 3) | `employees`, `employee_employment_details`, `employee_employment_history`, `employee_documents`, `employee_document_versions`, `employee_contracts`, `employee_contract_versions`, `employee_right_to_work_records`, `employee_visa_records`, `employee_compliance_history`, `compliance_reminders` | Yes | Verified via `employees`, `compliance_reminders`, and fail-closed checks. |
| Tenant-Scoped (Ph 4) | `workforce_settings`, `shifts`, `employee_availability`, `attendance_sessions`, `attendance_breaks`, `attendance_corrections`, `leave_types`, `leave_requests`, `leave_decisions`, `employee_leave_balances`, `leave_balance_transactions` | Yes | Verified fail-closed and cross-tenant isolation on `shifts`, `attendance_sessions`, `leave_requests`. |
| Tenant/Recipient (Ph 5) | `billing_customers`, `business_subscriptions`, `billing_invoices`, `subscription_history`, `notifications`, `notification_preferences`, `notification_outbox`, `notification_deliveries` | Yes | Verified fail-closed and cross-tenant isolation on all 6 core tables; `notifications` also recipient-scoped. |
