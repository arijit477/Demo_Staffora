# Staffora P6.6 — End-to-End & Integration Test Report

| Scenario | Scope | Automated Coverage | Result |
| :--- | :--- | :--- | :--- |
| 1. Business onboarding | Auth + business creation + owner membership | `test_auth.py`, `test_businesses.py`, `authAndBusiness.test.tsx` | PASS |
| 2. Multi-tenant isolation | Business switching + cross-tenant blocks + Neon RLS | `test_businesses.py`, `test_rls_postgres.py` | PASS |
| 3. Employee lifecycle | Create, employment details, contracts, docs, RTW/visa | `test_employees.py`, `test_contracts_documents.py`, `hrCompliance.test.tsx` | PASS |
| 4. Compliance workflow | Expiry classification + reminders + outbox | `test_compliance_reminders.py`, `test_notifications.py` | PASS |
| 5. Workforce scheduling | Availability, conflicts, DST/midnight, publish + notify | `test_scheduling.py`, `test_notifications.py`, `workforce.test.tsx` | PASS |
| 6. Attendance | Clock-in/out, breaks, duplicate block, audited corrections | `test_attendance.py`, `workforce.test.tsx` | PASS |
| 7. Leave management | Request, self-approval block, atomic approve, schedule block | `test_leave.py`, `workforce.test.tsx` | PASS |
| 8. Subscription lifecycle | Test checkout, webhook sync, entitlements, cancel read-only | `test_billing.py`, `billingAndNotifications.test.tsx` | PASS (Mock Stripe) |
| 9. Notifications | In-app, unread, preferences, SMS opt-out, outbox retries | `test_notifications.py`, `billingAndNotifications.test.tsx` | PASS (Mock SES/Twilio) |
| 10. Session security | JWT expiry, refresh rotation, reuse detection, logout-all | `test_auth.py` | PASS |
| 11. UK timezone & DST | `Europe/London` BST/GMT transitions & overnight shifts | `test_scheduling.py` | PASS |
| Browser E2E (Playwright) | Chromium/Firefox/WebKit live browser run | Not installed/executed against live server | **BLOCKED** (run in CI/staging) |
