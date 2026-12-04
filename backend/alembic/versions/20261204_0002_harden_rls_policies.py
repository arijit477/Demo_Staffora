"""Phase 2.1: tighten RLS insert policies on memberships and audit_logs.

Revision ID: 0002_harden_rls_policies
Revises: 0001_phase2_foundation
Create Date: 2026-12-04
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0002_harden_rls_policies"
down_revision: str | None = "0001_phase2_foundation"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_TENANT_EXPR = "NULLIF(current_setting('app.current_business_id', true), '')::uuid"
_USER_EXPR = "NULLIF(current_setting('app.current_user_id', true), '')::uuid"


def upgrade() -> None:
    # Remove overly broad OR user_id = app.current_user_id on membership INSERT:
    # memberships may only be inserted when app.current_business_id matches business_id.
    op.execute("DROP POLICY IF EXISTS rls_memberships_insert ON user_business_memberships;")
    op.execute(
        f"""
        CREATE POLICY rls_memberships_insert ON user_business_memberships
            FOR INSERT WITH CHECK (business_id = {_TENANT_EXPR});
        """
    )

    # Tighten audit_logs INSERT so non-tenant logs cannot spoof another actor_user_id.
    op.execute("DROP POLICY IF EXISTS rls_audit_logs_insert ON audit_logs;")
    op.execute(
        f"""
        CREATE POLICY rls_audit_logs_insert ON audit_logs
            FOR INSERT WITH CHECK (
                business_id = {_TENANT_EXPR}
                OR (
                    business_id IS NULL
                    AND (actor_user_id = {_USER_EXPR} OR actor_user_id IS NULL)
                )
            );
        """
    )


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS rls_audit_logs_insert ON audit_logs;")
    op.execute(
        f"""
        CREATE POLICY rls_audit_logs_insert ON audit_logs
            FOR INSERT WITH CHECK (
                business_id = {_TENANT_EXPR}
                OR (business_id IS NULL)
            );
        """
    )

    op.execute("DROP POLICY IF EXISTS rls_memberships_insert ON user_business_memberships;")
    op.execute(
        f"""
        CREATE POLICY rls_memberships_insert ON user_business_memberships
            FOR INSERT WITH CHECK (
                business_id = {_TENANT_EXPR}
                OR user_id = {_USER_EXPR}
            );
        """
    )
