# Staffora P6.11 — Backup, Disaster Recovery & Rollback Plan

## 1. Backup & Recovery
- **Database (Neon PostgreSQL)**: Leverage Neon Point-in-Time Recovery (PITR) and branching; confirm retention window against the selected Neon billing tier before launch.
- **Document Storage (AWS S3)**: Enable S3 Bucket Versioning and lifecycle rules for noncurrent versions so accidental deletions can be restored.
- **Proposed Targets (Pending Approval)**: RPO <= 15 minutes (Neon WAL/PITR), RTO <= 2 hours.
- **Restore Verification**: Before launch, restore a Neon branch from PITR and re-run `test_rls_postgres.py` + `alembic current` to confirm roles and RLS policies.

## 2. Deployment Rollback Runbook
1. **Application Container Rollback**: Revert ECS task definition to previous immutable image digest.
2. **Database Migration Rollback**: Prefer backward-compatible forward-fix migrations; only run `alembic downgrade -1` if verified non-destructive.
3. **Frontend Rollback**: Repoint CloudFront/S3 artifact or re-upload previous `dist/` build and invalidate CloudFront cache.
