"""Phase 2: auth, businesses, memberships, RBAC, audit logs, and PostgreSQL RLS.

Revision ID: 0001_phase2_foundation
Revises:
Create Date: 2026-12-04
"""

from collections.abc import Sequence
from uuid import uuid4

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0001_phase2_foundation"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_TENANT_EXPR = "NULLIF(current_setting('app.current_business_id', true), '')::uuid"
_USER_EXPR = "NULLIF(current_setting('app.current_user_id', true), '')::uuid"


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("full_name", sa.String(160), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("is_platform_admin", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("status", sa.String(30), nullable=False, server_default="active"),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.CheckConstraint("status IN ('active', 'suspended', 'pending')", name="ck_users_status"),
    )
    op.create_index("ix_users_is_active", "users", ["is_active"])
    op.create_index("ix_users_email_lower", "users", [sa.text("lower(email)")], unique=True)

    op.create_table(
        "roles",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("code", sa.String(50), nullable=False, unique=True),
        sa.Column("name", sa.String(80), nullable=False),
        sa.Column("scope", sa.String(20), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.CheckConstraint("scope IN ('platform', 'tenant')", name="ck_roles_scope"),
    )

    op.create_table(
        "permissions",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("code", sa.String(80), nullable=False, unique=True),
        sa.Column("module", sa.String(50), nullable=False),
        sa.Column("description", sa.String(255), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )
    op.create_index("ix_permissions_module", "permissions", ["module"])

    op.create_table(
        "role_permissions",
        sa.Column(
            "role_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("roles.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "permission_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("permissions.id", ondelete="CASCADE"),
            primary_key=True,
        ),
    )

    op.create_table(
        "businesses",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("slug", sa.String(100), nullable=False, unique=True),
        sa.Column("business_type", sa.String(60), nullable=False),
        sa.Column("business_email", sa.String(255), nullable=False),
        sa.Column("contact_number", sa.String(30), nullable=True),
        sa.Column("address_line_1", sa.String(200), nullable=False),
        sa.Column("city", sa.String(80), nullable=True),
        sa.Column("postcode", sa.String(16), nullable=False),
        sa.Column("country", sa.String(2), nullable=False, server_default="GB"),
        sa.Column("timezone", sa.String(64), nullable=False, server_default="Europe/London"),
        sa.Column("status", sa.String(30), nullable=False, server_default="active"),
        sa.Column(
            "holiday_year_start_month", sa.SmallInteger(), nullable=False, server_default="4"
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.CheckConstraint(
            "status IN ('trialing', 'active', 'suspended', 'archived')",
            name="ck_businesses_status",
        ),
        sa.CheckConstraint(
            "holiday_year_start_month BETWEEN 1 AND 12",
            name="ck_businesses_holiday_month",
        ),
    )

    op.create_table(
        "business_locations",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "business_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("businesses.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("address_line_1", sa.String(200), nullable=False),
        sa.Column("city", sa.String(80), nullable=False),
        sa.Column("postcode", sa.String(16), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.UniqueConstraint("business_id", "name", name="uq_business_locations_business_name"),
        sa.UniqueConstraint("id", "business_id", name="uq_business_locations_id_business"),
    )
    op.create_index("ix_business_locations_business_id", "business_locations", ["business_id"])

    op.create_table(
        "user_business_memberships",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "business_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("businesses.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "role_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("roles.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("status", sa.String(30), nullable=False, server_default="active"),
        sa.Column("invited_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.UniqueConstraint("user_id", "business_id", name="uq_memberships_user_business"),
        sa.CheckConstraint(
            "status IN ('invited', 'active', 'suspended', 'revoked')",
            name="ck_memberships_status",
        ),
    )
    op.create_index("ix_memberships_business_id", "user_business_memberships", ["business_id"])
    op.create_index(
        "ix_memberships_business_status",
        "user_business_memberships",
        ["business_id", "status"],
    )

    op.create_table(
        "user_sessions",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "active_business_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("businesses.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("token_family_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("user_agent", sa.String(255), nullable=True),
        sa.Column("ip_hash", sa.String(64), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )
    op.create_index("ix_user_sessions_user_id", "user_sessions", ["user_id"])
    op.create_index("ix_user_sessions_token_family_id", "user_sessions", ["token_family_id"])

    op.create_table(
        "refresh_tokens",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "session_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("user_sessions.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("token_hash", sa.String(128), nullable=False, unique=True),
        sa.Column("token_family_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )
    op.create_index("ix_refresh_tokens_session_id", "refresh_tokens", ["session_id"])
    op.create_index("ix_refresh_tokens_token_family_id", "refresh_tokens", ["token_family_id"])

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "business_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("businesses.id", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column(
            "actor_user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column("action", sa.String(80), nullable=False),
        sa.Column("entity_type", sa.String(60), nullable=False),
        sa.Column("entity_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("request_id", sa.String(64), nullable=True),
        sa.Column("ip_hash", sa.String(64), nullable=True),
        sa.Column(
            "metadata",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )
    op.create_index("ix_audit_logs_business_created", "audit_logs", ["business_id", "created_at"])
    op.create_index("ix_audit_logs_actor_created", "audit_logs", ["actor_user_id", "created_at"])
    op.create_index("ix_audit_logs_entity", "audit_logs", ["entity_type", "entity_id"])

    # Seed reference roles & permissions
    _seed_rbac()

    # Enable & force PostgreSQL Row-Level Security on tenant-owned tables
    _apply_rls_policies()


def _seed_rbac() -> None:
    roles_table = sa.table(
        "roles",
        sa.column("id", sa.Uuid),
        sa.column("code", sa.String),
        sa.column("name", sa.String),
        sa.column("scope", sa.String),
    )
    perms_table = sa.table(
        "permissions",
        sa.column("id", sa.Uuid),
        sa.column("code", sa.String),
        sa.column("module", sa.String),
        sa.column("description", sa.String),
    )
    rp_table = sa.table(
        "role_permissions",
        sa.column("role_id", sa.Uuid),
        sa.column("permission_id", sa.Uuid),
    )

    role_ids = {
        "super_admin": uuid4(),
        "business_admin": uuid4(),
        "manager": uuid4(),
        "employee": uuid4(),
    }
    op.bulk_insert(
        roles_table,
        [
            {
                "id": role_ids["super_admin"],
                "code": "super_admin",
                "name": "Super Admin",
                "scope": "platform",
            },
            {
                "id": role_ids["business_admin"],
                "code": "business_admin",
                "name": "Business Admin",
                "scope": "tenant",
            },
            {"id": role_ids["manager"], "code": "manager", "name": "Manager", "scope": "tenant"},
            {"id": role_ids["employee"], "code": "employee", "name": "Employee", "scope": "tenant"},
        ],
    )

    perm_defs = [
        ("business.read", "businesses", "Read active business details"),
        ("business.update", "businesses", "Update business settings and profile"),
        ("membership.read", "businesses", "View business team memberships"),
        ("membership.invite", "businesses", "Invite users to business"),
        ("membership.update_role", "businesses", "Update member roles within business"),
        ("employee.read", "employees", "Read employee profiles"),
        ("employee.update", "employees", "Create or update employee profiles"),
        ("compliance.read", "compliance", "Read right-to-work and visa compliance"),
        ("compliance.update", "compliance", "Update right-to-work and visa compliance"),
        ("platform.business.manage", "platform", "Manage platform tenant accounts"),
    ]
    perm_ids = {code: uuid4() for code, _, _ in perm_defs}
    op.bulk_insert(
        perms_table,
        [
            {"id": perm_ids[code], "code": code, "module": mod, "description": desc}
            for code, mod, desc in perm_defs
        ],
    )

    role_perm_map = {
        "super_admin": ["platform.business.manage"],
        "business_admin": [
            "business.read",
            "business.update",
            "membership.read",
            "membership.invite",
            "membership.update_role",
            "employee.read",
            "employee.update",
            "compliance.read",
            "compliance.update",
        ],
        "manager": ["business.read", "membership.read", "employee.read", "compliance.read"],
        "employee": ["business.read"],
    }
    op.bulk_insert(
        rp_table,
        [
            {"role_id": role_ids[r_code], "permission_id": perm_ids[p_code]}
            for r_code, p_codes in role_perm_map.items()
            for p_code in p_codes
        ],
    )


def _apply_rls_policies() -> None:
    # 1. business_locations: strict tenant isolation
    op.execute("ALTER TABLE business_locations ENABLE ROW LEVEL SECURITY;")
    op.execute("ALTER TABLE business_locations FORCE ROW LEVEL SECURITY;")
    op.execute(
        f"CREATE POLICY rls_business_locations_select ON business_locations "
        f"FOR SELECT USING (business_id = {_TENANT_EXPR});"
    )
    op.execute(
        f"CREATE POLICY rls_business_locations_insert ON business_locations "
        f"FOR INSERT WITH CHECK (business_id = {_TENANT_EXPR});"
    )
    op.execute(
        f"CREATE POLICY rls_business_locations_update ON business_locations "
        f"FOR UPDATE USING (business_id = {_TENANT_EXPR}) "
        f"WITH CHECK (business_id = {_TENANT_EXPR});"
    )
    op.execute(
        f"CREATE POLICY rls_business_locations_delete ON business_locations "
        f"FOR DELETE USING (business_id = {_TENANT_EXPR});"
    )

    # 2. user_business_memberships: bootstrap via current_user_id, mutations via business_id
    op.execute("ALTER TABLE user_business_memberships ENABLE ROW LEVEL SECURITY;")
    op.execute("ALTER TABLE user_business_memberships FORCE ROW LEVEL SECURITY;")
    op.execute(
        f"CREATE POLICY rls_memberships_select ON user_business_memberships "
        f"FOR SELECT USING (business_id = {_TENANT_EXPR} OR user_id = {_USER_EXPR});"
    )
    op.execute(
        f"CREATE POLICY rls_memberships_insert ON user_business_memberships "
        f"FOR INSERT WITH CHECK (business_id = {_TENANT_EXPR} OR user_id = {_USER_EXPR});"
    )
    op.execute(
        f"CREATE POLICY rls_memberships_update ON user_business_memberships "
        f"FOR UPDATE USING (business_id = {_TENANT_EXPR}) "
        f"WITH CHECK (business_id = {_TENANT_EXPR});"
    )

    # 3. businesses: tenant-scoped or member discovery via user_business_memberships
    op.execute("ALTER TABLE businesses ENABLE ROW LEVEL SECURITY;")
    op.execute("ALTER TABLE businesses FORCE ROW LEVEL SECURITY;")
    op.execute(
        f"CREATE POLICY rls_businesses_select ON businesses "
        f"FOR SELECT USING ("
        f"id = {_TENANT_EXPR} OR EXISTS ("
        f"SELECT 1 FROM user_business_memberships m "
        f"WHERE m.business_id = businesses.id "
        f"AND m.user_id = {_USER_EXPR} AND m.status = 'active'"
        f"));"
    )
    op.execute(
        f"CREATE POLICY rls_businesses_insert ON businesses "
        f"FOR INSERT WITH CHECK ({_USER_EXPR} IS NOT NULL);"
    )
    op.execute(
        f"CREATE POLICY rls_businesses_update ON businesses "
        f"FOR UPDATE USING (id = {_TENANT_EXPR}) WITH CHECK (id = {_TENANT_EXPR});"
    )

    # 4. audit_logs: immutable, tenant-scoped or actor-scoped for non-tenant auth events
    op.execute("ALTER TABLE audit_logs ENABLE ROW LEVEL SECURITY;")
    op.execute("ALTER TABLE audit_logs FORCE ROW LEVEL SECURITY;")
    op.execute(
        f"CREATE POLICY rls_audit_logs_select ON audit_logs "
        f"FOR SELECT USING ("
        f"business_id = {_TENANT_EXPR} "
        f"OR (business_id IS NULL AND actor_user_id = {_USER_EXPR})"
        f");"
    )
    op.execute(
        f"CREATE POLICY rls_audit_logs_insert ON audit_logs "
        f"FOR INSERT WITH CHECK (business_id = {_TENANT_EXPR} OR (business_id IS NULL));"
    )


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS rls_audit_logs_insert ON audit_logs;")
    op.execute("DROP POLICY IF EXISTS rls_audit_logs_select ON audit_logs;")
    op.execute("ALTER TABLE audit_logs DISABLE ROW LEVEL SECURITY;")

    op.execute("DROP POLICY IF EXISTS rls_businesses_update ON businesses;")
    op.execute("DROP POLICY IF EXISTS rls_businesses_insert ON businesses;")
    op.execute("DROP POLICY IF EXISTS rls_businesses_select ON businesses;")
    op.execute("ALTER TABLE businesses DISABLE ROW LEVEL SECURITY;")

    op.execute("DROP POLICY IF EXISTS rls_memberships_update ON user_business_memberships;")
    op.execute("DROP POLICY IF EXISTS rls_memberships_insert ON user_business_memberships;")
    op.execute("DROP POLICY IF EXISTS rls_memberships_select ON user_business_memberships;")
    op.execute("ALTER TABLE user_business_memberships DISABLE ROW LEVEL SECURITY;")

    op.execute("DROP POLICY IF EXISTS rls_business_locations_delete ON business_locations;")
    op.execute("DROP POLICY IF EXISTS rls_business_locations_update ON business_locations;")
    op.execute("DROP POLICY IF EXISTS rls_business_locations_insert ON business_locations;")
    op.execute("DROP POLICY IF EXISTS rls_business_locations_select ON business_locations;")
    op.execute("ALTER TABLE business_locations DISABLE ROW LEVEL SECURITY;")

    op.drop_table("audit_logs")
    op.drop_table("refresh_tokens")
    op.drop_table("user_sessions")
    op.drop_table("user_business_memberships")
    op.drop_table("business_locations")
    op.drop_table("businesses")
    op.drop_table("role_permissions")
    op.drop_table("permissions")
    op.drop_table("roles")
    op.drop_table("users")
