# Staffora

**Staffora** is a commercial multi-tenant HR and employee compliance SaaS platform built for UK small and medium-sized businesses—including restaurants, takeaways, barbershops, and hair salons.

> **Current Phase:** Phase 1.1 — Project Structure and Architecture Foundation (documentation and repository scaffold only; application features are not yet implemented).

---

## Architecture & Technology Stack

- **Architecture:** Modular Monolith with strict layer boundaries (`API` -> `Service` -> `Repository` -> `Database`) and feature-based frontend organisation.
- **Frontend:** React, TypeScript, Vite, Tailwind CSS, shadcn/ui
- **Backend:** Python 3.12+, FastAPI, SQLAlchemy 2, Pydantic v2
- **Database:** Neon Serverless PostgreSQL with PostgreSQL Row-Level Security (RLS) and Alembic
- **Infrastructure:** Docker, Docker Compose, Redis, AWS-compatible deployment architecture
- **Testing:** Pytest, Vitest, Playwright

---

## Repository Structure

```text
staffora/
├── frontend/               # React + TypeScript SPA (to be scaffolded in Phase 1.2+)
├── backend/                # FastAPI modular monolith (to be scaffolded in Phase 1.2+)
├── infrastructure/
│   ├── docker/             # Container build definitions
│   ├── aws/                # AWS-compatible deployment definitions
│   └── scripts/            # Automation and operational scripts
├── docs/
│   ├── requirements/       # Product Requirements Document (PRD.md)
│   ├── architecture/       # System Architecture & UI/UX Specifications
│   ├── database/           # Database, RLS, and migration docs
│   ├── api/                # API contracts and guidelines
│   ├── security/           # Security boundaries and compliance controls
│   ├── deployment/         # Deployment and environment guides
│   └── P1_1_REPORT.md      # Phase 1.1 completion report
├── .gitignore
├── .env.example
├── docker-compose.yml
├── README.md
└── AGENTS.md               # Engineering & AI-agent coding standards
```

---

## Key Documentation

- [AGENTS.md](AGENTS.md) — Coding standards, naming conventions, layer rules, and security-first principles
- [System Architecture](docs/architecture/SYSTEM_ARCHITECTURE.md) — Modular monolith design, layer responsibilities, Neon PostgreSQL & RLS strategy
- [Product Requirements Document (PRD)](docs/requirements/PRD.md) — Four user portals, 13 functional modules, MVP vs. future scope
- [UI/UX Specification](docs/architecture/UI_UX_SPECIFICATION.md) — Deep navy/teal design system, responsive layouts, and portal navigation
- [Database Design](docs/database/DATABASE_DESIGN.md) — 24-entity schema, tenant isolation, fail-closed RLS (`app.current_business_id`), and retention
- [Database ERD](docs/database/STAFFORA_ERD.md) — Mermaid entity-relationship diagram
- [Local Dev Setup](docs/deployment/LOCAL_DEV_SETUP.md) — Native and Docker Compose startup instructions
- [Authentication Design](docs/security/AUTHENTICATION_DESIGN.md) — Argon2id, JWT/refresh rotation, HttpOnly cookies, and CSRF
- [Multi-Tenant Security](docs/security/MULTI_TENANT_SECURITY.md) — Transaction-local RLS (`app.current_business_id`) and role separation
- [RBAC Permission Matrix](docs/security/RBAC_PERMISSION_MATRIX.md) — Roles, permissions, and anti-escalation rules
- [API Endpoints](docs/api/API_ENDPOINTS.md) — Phase 2 REST endpoint reference
- [Phase 1 Final Report](docs/P1_FINAL_REPORT.md) — Phase 1 completion report and validation results
- [Phase 2 Final Report](docs/P2_FINAL_REPORT.md) — Phase 2 completion report and validation results
- [Phase 2.1 Security Verification](docs/P2_SECURITY_VERIFICATION_REPORT.md) — Live Neon RLS & Redis rate limiter verification
- [Phase 3 Implementation Plan](docs/P3_IMPLEMENTATION_PLAN.md) — Phase 3 stages, RBAC extensions, and security boundaries
- [Phase 3 Database Schema](docs/P3_DATABASE_SCHEMA.md) — 11 HR & compliance tables with RLS
- [Phase 3 API Documentation](docs/P3_API_DOCUMENTATION.md) — Employee, contract, document, compliance, and reminder APIs
- [Phase 3 Security Review](docs/P3_SECURITY_REVIEW.md) — Salary RBAC, storage security, and RLS review
- [Phase 3 Final Report](docs/P3_FINAL_REPORT.md) — Phase 3 completion report and test evidence

---

## Local Setup (Foundation)

1. Copy `.env.example` to `.env` and replace placeholder values with local development configuration (never commit `.env` or real credentials).
2. Start local supporting services (Redis):
   ```bash
   docker compose up -d
   ```

---

## Security & Data Policy

- **Fictional data only**: Never commit real employee records, live visa/passport documents, or production credentials.
- **Tenant isolation**: Enforced via both application RBAC and PostgreSQL Row-Level Security (RLS).
- **Super Admin boundary**: Platform Super Admins manage tenants and subscriptions without unrestricted access to confidential employee HR records.
- **Workforce Management (Phase 4)**: Weekly shift scheduling, employee availability, server-timestamped attendance clock-in/out with breaks and audited corrections, and leave management with atomic approvals and balance tracking.
- **Billing & Notifications (Phase 5)**: Stripe subscription billing (test-mode plans, hosted Checkout/Portal, signature-verified webhooks, entitlements) and multi-channel notifications (in-app centre, preferences, SES email, Twilio SMS, transactional outbox).
