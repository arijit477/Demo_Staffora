"""Phase 4: scheduling, attendance, leave management, workforce settings, RBAC & RLS.

Revision ID: 0004_phase4_workforce
Revises: 0003_phase3_hr_compliance
Create Date: 2026-12-04
"""

from collections.abc import Sequence
from uuid import uuid4

import sqlalchemy as sa

from alembic import op

revision: str = "0004_phase4_workforce"
down_revision: str | None = "0003_phase3_hr_compliance"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_TENANT_EXPR = "NULLIF(current_setting('app.current_business_id', true), '')::uuid"

_MUTABLE_TENANT_TABLES = [
    "workforce_settings",
    "shifts",
    "employee_availability",
    "attendance_sessions",
    "attendance_breaks",
    "leave_types",
    "leave_requests",
    "employee_leave_balances",
]

_IMMUTABLE_TENANT_TABLES = [
    "attendance_corrections",
    "leave_decisions",
    "leave_balance_transactions",
]


def upgrade() -> None:
    op.create_table(
        "workforce_settings",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column(
            "default_timezone", sa.String(64), nullable=False, server_default="Europe/London"
        ),
        sa.Column("week_start_day", sa.SmallInteger(), nullable=False, server_default="0"),
        sa.Column("max_weekly_hours", sa.Numeric(5, 2), nullable=False, server_default="48.00"),
        sa.Column(
            "min_rest_hours_between_shifts",
            sa.Numeric(5, 2),
            nullable=False,
            server_default="11.00",
        ),
        sa.Column(
            "max_shift_duration_hours", sa.Numeric(5, 2), nullable=False, server_default="12.00"
        ),
        sa.Column("default_break_minutes", sa.Integer(), nullable=False, server_default="30"),
        sa.Column("publish_notice_hours", sa.Integer(), nullable=False, server_default="24"),
        sa.Column("late_grace_minutes", sa.Integer(), nullable=False, server_default="5"),
        sa.Column("allow_multiple_breaks", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("leave_year_start_month", sa.SmallInteger(), nullable=False, server_default="4"),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        sa.UniqueConstraint("business_id", name="uq_workforce_settings_business"),
        sa.CheckConstraint("week_start_day BETWEEN 0 AND 6", name="ck_wf_week_start"),
        sa.CheckConstraint(
            "max_weekly_hours > 0 AND max_weekly_hours <= 168", name="ck_wf_max_hrs"
        ),
        sa.CheckConstraint(
            "late_grace_minutes >= 0 AND late_grace_minutes <= 120", name="ck_wf_grace"
        ),
        sa.CheckConstraint(
            "leave_year_start_month BETWEEN 1 AND 12", name="ck_wf_leave_year_month"
        ),
    )

    op.create_table(
        "shifts",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("location_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("employee_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("shift_type", sa.String(24), nullable=False, server_default="regular"),
        sa.Column("role_label", sa.String(80), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("break_minutes", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(24), nullable=False, server_default="draft"),
        sa.Column("notes", sa.String(500), nullable=True),
        sa.Column(
            "created_by_user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["location_id", "business_id"],
            ["business_locations.id", "business_locations.business_id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["employee_id", "business_id"],
            ["employees.id", "employees.business_id"],
            ondelete="RESTRICT",
        ),
        sa.UniqueConstraint("id", "business_id", name="uq_shifts_id_business"),
        sa.CheckConstraint(
            "shift_type IN ('regular', 'opening', 'closing', 'split', 'custom')",
            name="ck_shifts_type",
        ),
        sa.CheckConstraint(
            "status IN ("
            "'draft', 'published', 'confirmed', 'in_progress', 'completed', 'cancelled', 'missed'"
            ")",
            name="ck_shifts_status",
        ),
        sa.CheckConstraint("ends_at > starts_at", name="ck_shifts_window"),
        sa.CheckConstraint("break_minutes >= 0 AND break_minutes <= 240", name="ck_shifts_break"),
    )
    op.create_index("ix_shifts_business_id", "shifts", ["business_id"])
    op.create_index("ix_shifts_business_window", "shifts", ["business_id", "starts_at", "ends_at"])
    op.create_index(
        "ix_shifts_business_emp_window", "shifts", ["business_id", "employee_id", "starts_at"]
    )

    op.create_table(
        "employee_availability",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("employee_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("day_of_week", sa.SmallInteger(), nullable=True),
        sa.Column("specific_date", sa.Date(), nullable=True),
        sa.Column("is_available", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("preferred_start_time", sa.Time(), nullable=True),
        sa.Column("preferred_end_time", sa.Time(), nullable=True),
        sa.Column("effective_from", sa.Date(), nullable=True),
        sa.Column("effective_to", sa.Date(), nullable=True),
        sa.Column("notes", sa.String(300), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["employee_id", "business_id"],
            ["employees.id", "employees.business_id"],
            ondelete="RESTRICT",
        ),
        sa.CheckConstraint(
            "day_of_week IS NULL OR (day_of_week BETWEEN 0 AND 6)", name="ck_avail_dow"
        ),
    )
    op.create_index("ix_availability_business_id", "employee_availability", ["business_id"])
    op.create_index(
        "ix_availability_business_emp",
        "employee_availability",
        ["business_id", "employee_id"],
    )

    op.create_table(
        "attendance_sessions",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("employee_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("location_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("shift_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("clock_in_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("clock_out_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("original_clock_in_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("original_clock_out_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(24), nullable=False, server_default="present"),
        sa.Column("notes", sa.String(500), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["employee_id", "business_id"],
            ["employees.id", "employees.business_id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["location_id", "business_id"],
            ["business_locations.id", "business_locations.business_id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["shift_id", "business_id"],
            ["shifts.id", "shifts.business_id"],
            ondelete="RESTRICT",
        ),
        sa.UniqueConstraint("id", "business_id", name="uq_attendance_id_business"),
        sa.CheckConstraint(
            "status IN ("
            "'not_started', 'present', 'late', 'on_break', 'completed', "
            "'absent', 'incomplete', 'pending_review'"
            ")",
            name="ck_attendance_status",
        ),
        sa.CheckConstraint(
            "clock_out_at IS NULL OR clock_out_at >= clock_in_at",
            name="ck_attendance_window",
        ),
    )
    op.create_index("ix_attendance_business_id", "attendance_sessions", ["business_id"])
    op.create_index(
        "uq_attendance_active_employee",
        "attendance_sessions",
        ["business_id", "employee_id"],
        unique=True,
        postgresql_where=sa.text("clock_out_at IS NULL"),
    )
    op.create_index(
        "ix_attendance_business_clockin",
        "attendance_sessions",
        ["business_id", "clock_in_at"],
    )

    op.create_table(
        "attendance_breaks",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("attendance_session_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("original_started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("original_ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_paid", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["attendance_session_id", "business_id"],
            ["attendance_sessions.id", "attendance_sessions.business_id"],
            ondelete="RESTRICT",
        ),
        sa.CheckConstraint("ended_at IS NULL OR ended_at >= started_at", name="ck_break_window"),
    )
    op.create_index(
        "ix_breaks_session", "attendance_breaks", ["business_id", "attendance_session_id"]
    )

    op.create_table(
        "attendance_corrections",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("attendance_session_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("break_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("field_name", sa.String(50), nullable=False),
        sa.Column("original_value", sa.String(100), nullable=True),
        sa.Column("corrected_value", sa.String(100), nullable=False),
        sa.Column("reason", sa.String(500), nullable=False),
        sa.Column(
            "corrected_by_user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["attendance_session_id", "business_id"],
            ["attendance_sessions.id", "attendance_sessions.business_id"],
            ondelete="RESTRICT",
        ),
    )
    op.create_index(
        "ix_corrections_session",
        "attendance_corrections",
        ["business_id", "attendance_session_id"],
    )

    op.create_table(
        "leave_types",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("code", sa.String(40), nullable=False),
        sa.Column("name", sa.String(80), nullable=False),
        sa.Column("is_paid", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("deducts_balance", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        sa.UniqueConstraint("id", "business_id", name="uq_leave_types_id_business"),
        sa.UniqueConstraint("business_id", "code", name="uq_leave_types_business_code"),
    )
    op.create_index("ix_leave_types_business_id", "leave_types", ["business_id"])

    op.create_table(
        "leave_requests",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("employee_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("leave_type_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("is_partial_day", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("total_days", sa.Numeric(5, 2), nullable=False),
        sa.Column("reason", sa.String(500), nullable=True),
        sa.Column("status", sa.String(24), nullable=False, server_default="pending"),
        sa.Column(
            "reviewed_by_user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["employee_id", "business_id"],
            ["employees.id", "employees.business_id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["leave_type_id", "business_id"],
            ["leave_types.id", "leave_types.business_id"],
            ondelete="RESTRICT",
        ),
        sa.UniqueConstraint("id", "business_id", name="uq_leave_requests_id_business"),
        sa.CheckConstraint("end_date >= start_date", name="ck_leave_req_dates"),
        sa.CheckConstraint("total_days > 0", name="ck_leave_req_days"),
        sa.CheckConstraint(
            "status IN ('draft', 'pending', 'approved', 'rejected', 'cancelled')",
            name="ck_leave_req_status",
        ),
    )
    op.create_index("ix_leave_requests_business_id", "leave_requests", ["business_id"])
    op.create_index(
        "ix_leave_requests_business_dates",
        "leave_requests",
        ["business_id", "start_date", "end_date"],
    )
    op.create_index(
        "ix_leave_requests_business_status", "leave_requests", ["business_id", "status"]
    )

    op.create_table(
        "leave_decisions",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("leave_request_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("decision", sa.String(24), nullable=False),
        sa.Column("decision_notes", sa.String(500), nullable=True),
        sa.Column(
            "decided_by_user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["leave_request_id", "business_id"],
            ["leave_requests.id", "leave_requests.business_id"],
            ondelete="RESTRICT",
        ),
        sa.CheckConstraint(
            "decision IN ('approved', 'rejected', 'cancelled')",
            name="ck_leave_decision_val",
        ),
    )
    op.create_index(
        "ix_leave_decisions_req", "leave_decisions", ["business_id", "leave_request_id"]
    )

    op.create_table(
        "employee_leave_balances",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("employee_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("leave_type_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("leave_year", sa.Integer(), nullable=False),
        sa.Column("unit", sa.String(16), nullable=False, server_default="days"),
        sa.Column("entitled_amount", sa.Numeric(6, 2), nullable=False),
        sa.Column("carried_over_amount", sa.Numeric(6, 2), nullable=False, server_default="0.00"),
        sa.Column("used_amount", sa.Numeric(6, 2), nullable=False, server_default="0.00"),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["employee_id", "business_id"],
            ["employees.id", "employees.business_id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["leave_type_id", "business_id"],
            ["leave_types.id", "leave_types.business_id"],
            ondelete="RESTRICT",
        ),
        sa.UniqueConstraint("id", "business_id", name="uq_leave_balances_id_business"),
        sa.UniqueConstraint(
            "business_id",
            "employee_id",
            "leave_type_id",
            "leave_year",
            name="uq_leave_balance_emp_type_year",
        ),
        sa.CheckConstraint("unit IN ('days', 'hours')", name="ck_leave_balance_unit"),
        sa.CheckConstraint(
            "entitled_amount >= 0 AND used_amount >= 0", name="ck_leave_balance_vals"
        ),
    )
    op.create_index("ix_leave_balances_business_id", "employee_leave_balances", ["business_id"])

    op.create_table(
        "leave_balance_transactions",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("leave_balance_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("leave_request_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("delta_amount", sa.Numeric(6, 2), nullable=False),
        sa.Column("reason", sa.String(255), nullable=False),
        sa.Column(
            "created_by_user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["leave_balance_id", "business_id"],
            ["employee_leave_balances.id", "employee_leave_balances.business_id"],
            ondelete="RESTRICT",
        ),
    )
    op.create_index(
        "ix_leave_tx_balance",
        "leave_balance_transactions",
        ["business_id", "leave_balance_id"],
    )

    _seed_phase4_permissions()
    _apply_phase4_rls()


def _seed_phase4_permissions() -> None:
    new_perms = [
        ("schedule.read", "scheduling", "View team schedules and shifts"),
        ("schedule.create", "scheduling", "Create shifts"),
        ("schedule.update", "scheduling", "Edit and cancel shifts"),
        ("schedule.publish", "scheduling", "Publish and unpublish schedules"),
        ("schedule.assign", "scheduling", "Assign employees to shifts"),
        ("attendance.read", "attendance", "View team attendance records and dashboard"),
        ("attendance.clock", "attendance", "Clock in/out and manage own breaks"),
        ("attendance.correct", "attendance", "Correct attendance and break timestamps"),
        ("attendance.review", "attendance", "Review and approve attendance records"),
        ("leave.read", "leave", "View team leave requests and calendar"),
        ("leave.request", "leave", "Submit own leave requests"),
        ("leave.approve", "leave", "Approve or reject leave requests"),
        ("leave.manage", "leave", "Manage leave types and policies"),
        ("leave.balance.read", "leave", "View leave balances"),
        ("leave.balance.manage", "leave", "Create and adjust leave balances"),
    ]
    perms_table = sa.table(
        "permissions",
        sa.column("id", sa.Uuid),
        sa.column("code", sa.String),
        sa.column("module", sa.String),
        sa.column("description", sa.String),
    )
    perm_ids = {code: uuid4() for code, _, _ in new_perms}
    op.bulk_insert(
        perms_table,
        [
            {"id": perm_ids[code], "code": code, "module": mod, "description": desc}
            for code, mod, desc in new_perms
        ],
    )

    for pid in perm_ids.values():
        op.execute(
            f"INSERT INTO role_permissions (role_id, permission_id) "
            f"SELECT id, '{pid}'::uuid FROM roles WHERE code = 'business_admin' "
            f"ON CONFLICT DO NOTHING;"
        )

    manager_codes = [
        "schedule.read",
        "schedule.create",
        "schedule.update",
        "schedule.publish",
        "schedule.assign",
        "attendance.read",
        "attendance.clock",
        "attendance.correct",
        "attendance.review",
        "leave.read",
        "leave.request",
        "leave.approve",
        "leave.balance.read",
    ]
    for code in manager_codes:
        pid = perm_ids[code]
        op.execute(
            f"INSERT INTO role_permissions (role_id, permission_id) "
            f"SELECT id, '{pid}'::uuid FROM roles WHERE code = 'manager' "
            f"ON CONFLICT DO NOTHING;"
        )

    for code in ["attendance.clock", "leave.request", "leave.balance.read"]:
        pid = perm_ids[code]
        op.execute(
            f"INSERT INTO role_permissions (role_id, permission_id) "
            f"SELECT id, '{pid}'::uuid FROM roles WHERE code = 'employee' "
            f"ON CONFLICT DO NOTHING;"
        )


def _apply_phase4_rls() -> None:
    for tbl in _MUTABLE_TENANT_TABLES:
        op.execute(f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY;")
        op.execute(f"ALTER TABLE {tbl} FORCE ROW LEVEL SECURITY;")
        op.execute(
            f"CREATE POLICY rls_{tbl}_select ON {tbl} "
            f"FOR SELECT USING (business_id = {_TENANT_EXPR});"
        )
        op.execute(
            f"CREATE POLICY rls_{tbl}_insert ON {tbl} "
            f"FOR INSERT WITH CHECK (business_id = {_TENANT_EXPR});"
        )
        op.execute(
            f"CREATE POLICY rls_{tbl}_update ON {tbl} "
            f"FOR UPDATE USING (business_id = {_TENANT_EXPR}) "
            f"WITH CHECK (business_id = {_TENANT_EXPR});"
        )

    for tbl in _IMMUTABLE_TENANT_TABLES:
        op.execute(f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY;")
        op.execute(f"ALTER TABLE {tbl} FORCE ROW LEVEL SECURITY;")
        op.execute(
            f"CREATE POLICY rls_{tbl}_select ON {tbl} "
            f"FOR SELECT USING (business_id = {_TENANT_EXPR});"
        )
        op.execute(
            f"CREATE POLICY rls_{tbl}_insert ON {tbl} "
            f"FOR INSERT WITH CHECK (business_id = {_TENANT_EXPR});"
        )


def downgrade() -> None:
    for tbl in _IMMUTABLE_TENANT_TABLES:
        op.execute(f"DROP POLICY IF EXISTS rls_{tbl}_insert ON {tbl};")
        op.execute(f"DROP POLICY IF EXISTS rls_{tbl}_select ON {tbl};")
        op.execute(f"ALTER TABLE {tbl} DISABLE ROW LEVEL SECURITY;")

    for tbl in _MUTABLE_TENANT_TABLES:
        op.execute(f"DROP POLICY IF EXISTS rls_{tbl}_update ON {tbl};")
        op.execute(f"DROP POLICY IF EXISTS rls_{tbl}_insert ON {tbl};")
        op.execute(f"DROP POLICY IF EXISTS rls_{tbl}_select ON {tbl};")
        op.execute(f"ALTER TABLE {tbl} DISABLE ROW LEVEL SECURITY;")

    op.execute(
        "DELETE FROM permissions WHERE code IN ("
        "'schedule.read', 'schedule.create', 'schedule.update', 'schedule.publish', "
        "'schedule.assign', 'attendance.read', 'attendance.clock', 'attendance.correct', "
        "'attendance.review', 'leave.read', 'leave.request', 'leave.approve', 'leave.manage', "
        "'leave.balance.read', 'leave.balance.manage'"
        ");"
    )

    op.drop_table("leave_balance_transactions")
    op.drop_table("employee_leave_balances")
    op.drop_table("leave_decisions")
    op.drop_table("leave_requests")
    op.drop_table("leave_types")
    op.drop_table("attendance_corrections")
    op.drop_table("attendance_breaks")
    op.drop_table("attendance_sessions")
    op.drop_table("employee_availability")
    op.drop_table("shifts")
    op.drop_table("workforce_settings")
