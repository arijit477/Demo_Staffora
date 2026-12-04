# Staffora — Product Requirements Document (PRD)

**Document Status:** Phase 1.1 Foundation  
**Product:** Staffora — Multi-Tenant HR & Employee Compliance SaaS  
**Target Market:** UK Small & Medium Businesses (Restaurants, Takeaways, Barbershops, Hair Salons, and Hospitality/Service SMBs)

---

## 1. Product Vision & Problem Statement

UK small businesses—particularly independent restaurants, takeaways, barbershops, and hair salons—face strict UK Home Office Right-to-Work (RTW) obligations, visa expiry tracking, employment contract compliance, and shift/holiday management. Many rely on spreadsheets, paper folders, or messaging apps, creating high risk of £45,000–£60,000 civil penalties for illegal working, missed visa renewals, and payroll/attendance disputes.

**Staffora** provides a single, mobile-friendly, multi-tenant SaaS platform tailored to shift-based UK SMBs, combining **compliance-first HR records**, **proactive expiry alerting**, **staff rota & attendance**, and **self-service portals**.

---

## 2. User Portals & Personas

Staffora exposes four distinct portals with strict role-based access control (RBAC):

### 2.1 Super Admin Portal (Platform Operator)
- **Who**: Staffora platform operations and support team.
- **Capabilities**:
  - View platform-wide health, tenant counts, subscription status, and billing metrics.
  - Provision, suspend, or archive business tenants and manage plan tiers.
  - Monitor platform audit events and background job health.
- **Privacy Boundary**: Super Admins **cannot** browse confidential employee personal data, right-to-work documents, or visa records by default. Support access requires explicit tenant consent, is time-bound, and is fully audited.

### 2.2 Business Admin Portal (Owner / HR Lead)
- **Who**: Restaurant owner, salon owner, or SMB HR administrator.
- **Capabilities**:
  - Full control over their business profile, locations/branches, and manager/employee accounts.
  - Manage employee records, Right-to-Work checks, visa expiry tracking, and contracts.
  - Publish rotas, approve attendance/timesheets, and manage holiday/absence policies.
  - View compliance readiness scores, export compliance packs, and manage SaaS billing.

### 2.3 Manager Portal (Shift / Site Supervisor)
- **Who**: Floor manager, head chef, or head barber overseeing daily operations.
- **Capabilities**:
  - Build and publish weekly staff rotas for assigned locations.
  - Review daily attendance (clock-in/out) and approve timesheets.
  - Approve or decline holiday/absence requests for their team.
  - View **non-confidential** operational compliance alerts (e.g., "Shift eligibility warning: visa expiring in 14 days") without unrestricted access to sensitive personal documents unless explicitly delegated.

### 2.4 Employee Portal (Staff Self-Service)
- **Who**: Front-of-house staff, kitchen staff, barbers, stylists.
- **Capabilities**:
  - Mobile-friendly view of upcoming shifts and published rotas.
  - Clock in/out (where enabled) and view submitted attendance.
  - Request holidays/time off and view remaining leave balance.
  - View and digitally acknowledge employment contracts and company policies.
  - View personal Right-to-Work/visa status and receive renewal reminders.

---

## 3. Functional Modules (MVP vs. Future Enhancements)

### 3.1 Authentication
- **MVP**:
  - Email + password sign-in with Argon2/bcrypt hashing.
  - JWT access + refresh token rotation; secure password reset flow.
  - Role-aware portal routing and invitation-based employee onboarding.
- **Future Enhancements**:
  - TOTP Multi-Factor Authentication (MFA) enforcement for Business Admins and Super Admins.
  - SSO (Google / Microsoft) and Passkey support.

### 3.2 Business Management
- **MVP**:
  - Business registration/onboarding, UK business details, and multi-location/branch support (e.g., "Camden Branch", "Soho Branch").
  - Business-level working hours, holiday year settings, and role assignment.
- **Future Enhancements**:
  - Multi-entity group hierarchies and franchise reporting.

### 3.3 Employee Management
- **MVP**:
  - Employee directory (full-time, part-time, casual/zero-hours), job role, location assignment, start/end dates, and emergency contact details.
  - Employee status lifecycle (`invited`, `active`, `on_leave`, `terminated`).
- **Future Enhancements**:
  - Custom onboarding checklists and payroll export integrations (Xero, Sage, QuickBooks).

### 3.4 Right-to-Work (RTW) Management
- **MVP**:
  - Structured UK RTW check records (British/Irish passport, Home Office share code, BRP/eVisa reference).
  - Recording check date, checker identity, verification method, and follow-up check due date.
  - Secure upload of verification evidence to private object storage (synthetic/fictional data in non-prod).
- **Future Enhancements**:
  - Certified Identity Service Provider (IDSP) API integration for automated digital RTW checks.

### 3.5 Visa Expiry Tracking
- **MVP**:
  - Visa category tracking (e.g., Skilled Worker, Student 20-hour term-time limit, Graduate, Dependant).
  - Automated expiry countdowns and tiered alert thresholds (90, 60, 30, 14, 7 days, and expired).
  - Work-hour restriction flags (e.g., flagging student visa weekly hour limits during rota scheduling).
- **Future Enhancements**:
  - Sponsor licence compliance dashboard and UKVI CoS tracking.

### 3.6 Documents and Contracts
- **MVP**:
  - Upload and categorise employment contracts, offer letters, handbook policies, and training certificates.
  - Employee digital acknowledgement (timestamp + user record) and expiry tracking for certifications (e.g., Food Hygiene Level 2).
- **Future Enhancements**:
  - Dynamic contract template generator and third-party e-signature integration.

### 3.7 Staff Rota
- **MVP**:
  - Weekly/daily shift planner by location and role.
  - Draft vs. Published rota states; shift assignment with overlap detection.
  - Soft warnings when scheduling staff with expired RTW/visa or exceeding visa hour caps.
- **Future Enhancements**:
  - Shift swap marketplace, open-shift bidding, and AI-assisted demand forecasting.

### 3.8 Attendance
- **MVP**:
  - Web/mobile clock-in and clock-out against scheduled shifts.
  - Manager review and approval of actual hours worked vs. rostered hours.
- **Future Enhancements**:
  - Geofenced clock-in, kiosk tablet PIN mode, and automated payroll timesheet sync.

### 3.9 Holiday and Absence
- **MVP**:
  - Annual leave entitlement tracking (days/hours) and UK statutory holiday year configuration.
  - Employee leave request submission; Manager/Business Admin approval or rejection with conflict visibility against the rota.
  - Sickness and unauthorised absence logging.
- **Future Enhancements**:
  - Automated pro-rata accrual calculations for variable-hour/zero-hour workers and Bradford Factor analytics.

### 3.10 Subscription Billing
- **MVP**:
  - Tiered SaaS plans (e.g., Starter, Growth, Multi-Site) based on active employee count and locations.
  - Stripe-backed checkout, subscription status tracking (`trialing`, `active`, `past_due`, `canceled`), and invoice history.
- **Future Enhancements**:
  - Usage-based add-ons (SMS alerts, extra storage) and annual invoicing.

### 3.11 Notifications
- **MVP**:
  - In-app notification centre and transactional email alerts for:
    - Visa & RTW expiry warnings.
    - Published rotas and shift changes.
    - Leave request outcomes and contract acknowledgement reminders.
- **Future Enhancements**:
  - SMS/WhatsApp reminders for shift changes and urgent compliance expiries.

### 3.12 Compliance Reporting
- **MVP**:
  - Business Compliance Readiness Dashboard (percentage of staff with valid RTW, upcoming expiries, missing contracts).
  - Exportable CSV/PDF compliance summary pack for inspections.
- **Future Enhancements**:
  - Scheduled weekly compliance digest emails and automated Home Office audit-pack bundling.

### 3.13 Audit Logs
- **MVP**:
  - Immutable append-only audit trail for authentication events, RBAC changes, RTW/visa updates, document access/downloads, and Super Admin tenant actions.
  - Filterable audit log viewer for Business Admins (tenant-scoped) and Super Admins (platform-scoped).
- **Future Enhancements**:
  - SIEM webhook streaming and long-term cold-storage archiving.

---

## 4. Non-Functional & Compliance Requirements

- **Multi-Tenant Isolation**: Strict logical isolation via `business_id` + PostgreSQL RLS.
- **UK GDPR & Data Minimisation**: Data hosted in UK/EU region (`eu-west-2`), encrypted at rest and in transit, with strict role-based document access.
- **Test & Seed Data Policy**: Only fictional data and synthetic documents may exist in development, staging, or automated tests.
- **Availability & Performance**: API p95 response time < 300ms for standard CRUD; responsive mobile-first Employee Portal for 4G/on-the-floor usage.
- **Workforce Management (Phase 4)**: Implemented weekly shift scheduling (with UK `Europe/London` timezone/DST handling, overnight shift splitting, overlap/leave/rest/weekly-hours checks), server-timestamped attendance (single active session enforcement, breaks, audited corrections with self-correction block), and leave management (atomic approval/rejection with self-approval block, balance transactions, and schedule conflict integration).
- **Billing & Notifications (Phase 5)**: Implemented Stripe-backed subscription management (test-mode plan catalogue pending commercial pricing approval, hosted Checkout & Portal, signature-verified idempotent webhooks, centralized entitlements) and multi-channel notifications (in-app notification centre, preference/SMS opt-out management, Amazon SES email & Twilio SMS providers, and transactional outbox with exponential backoff retries).
