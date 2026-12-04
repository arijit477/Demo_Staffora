# Staffora P6.10 — Deployment Architecture, CI/CD & Environment Guide

## 1. Recommended AWS + Neon Architecture
- **Frontend**: Static Vite build deployed to private **AWS S3** + **CloudFront** (ACM TLS, OAC).
- **Backend API & Workers**: **AWS ECS Fargate** (`uvicorn` API service behind ALB + `celery worker` + single-replica `celery beat`), using **IAM Task Roles** for S3 and SES (zero long-lived AWS keys).
- **Database**: **Neon Serverless PostgreSQL** (`eu-west-2` or EU region), separate `staffora_app` (`NOBYPASSRLS`) runtime role and migration role.
- **Cache/Broker**: Managed Redis (ElastiCache / Upstash with TLS).
- **Secrets**: AWS Secrets Manager / SSM Parameter Store.

## 2. CI/CD & Docker Hardening
- `infrastructure/docker/backend.Dockerfile` runs as non-root `staffora` user with `HEALTHCHECK`.
- `docker-compose.yml` defines `redis`, `backend`, `frontend`, `celery-worker`, and `celery-beat`.
- `.github/workflows/ci.yml` runs backend (`uv sync`, `ruff`, `alembic upgrade head`, `pytest` against PostgreSQL 16 + Redis 7) and frontend (`npm ci`, `typecheck`, `lint`, `test`, `build`).
- **Cost & Approval**: No paid AWS resources have been provisioned. Production deployment and pricing estimates require explicit business approval.
