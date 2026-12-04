# Staffora P6.12 — Project Handover & Demo Guide

## 1. Repository & Ownership Transfer Checklist
- Transfer administrative ownership to the authorized business owner for: GitHub repository, Neon PostgreSQL project, AWS account (S3, SES, ECS, CloudWatch, Secrets Manager), Stripe account, Twilio account, and DNS/Domain registrar.
- Never store production secrets in Git or handover docs; populate environment variables from `.env.example` via AWS Secrets Manager.

## 2. Non-Production Demo Seed Helper
- `infrastructure/scripts/seed_demo.py` is explicitly guarded against `APP_ENV=production` and uses strictly fictional UK SMB data (`Camden Grill`, `Soho Bistro`).

## 3. Maintenance Procedures
- Run `uv run ruff check .` and `uv run pytest -v` (backend) and `npm run typecheck && npm run lint && npm run test && npm run build` (frontend) on every PR via `.github/workflows/ci.yml`.
- Monitor `/api/v1/health/ready`, `/api/v1/metrics`, and `notification_outbox` `permanently_failed` records.
