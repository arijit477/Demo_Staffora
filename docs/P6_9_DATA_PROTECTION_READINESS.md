# Staffora P6.9 — UK Data Protection Readiness & Data Lifecycle

> **Disclaimer**: Technical controls alone do not constitute UK GDPR legal compliance. Privacy notices, Data Processing Agreements (DPAs), retention schedule approval, and ICO registration remain the responsibility of the data controller/legal counsel.

## 1. Personal Data Inventory & Minimization
- **Categories**: Employee identity/contact, employment details/contracts, RTW/visa records, attendance/leave records, auth sessions, billing customer IDs, audit logs.
- **Minimization**: Opaque S3 keys (zero PII in paths), no sensitive immigration details in email/SMS/in-app subjects, salary fields gated by `employee.salary.read`, leave reasons hidden from unauthorized viewers.

## 2. Retention, Data Subject Requests & Incident Response
- **Retention**: Configurable policies must be approved by business/legal counsel before enabling automated purging (UK tax/employment/RTW statutory minimums vary by record type).
- **Residency**: Verify Neon project region (`eu-west-2` London recommended), S3 bucket (`eu-west-2`), SES (`eu-west-2`), and international transfer safeguards (UK IDTA/SCCs for US-headquartered processors such as Stripe/Twilio).
- **Right-to-Work Disclaimer**: Staffora tracks employer-recorded RTW/visa dates and reminders; it does not perform official UK Home Office verification.
- **Incident Response**: On suspected breach, revoke sessions (`POST /api/v1/auth/logout-all`), rotate secrets/keys, preserve `audit_logs`, assess ICO 72-hour notification obligation with legal counsel.
