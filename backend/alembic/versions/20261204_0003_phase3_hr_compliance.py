"""Phase 3: employees, contracts, documents, compliance, reminders, RBAC & RLS.

Revision ID: 0003_phase3_hr_compliance
Revises: 0002_harden_rls_policies
Create Date: 2026-12-04
"""

from collections.abc import Sequence
from uuid import uuid4

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0003_phase3_hr_compliance"
down_revision: str | None = "0002_harden_rls_policies"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_TENANT_EXPR = "NULLIF(current_setting('app.current_business_id', true), '')::uuid"

_MUTABLE_TENANT_TABLES = [
    "employees",
    "employee_employment_details",
    "employee_documents",
    "employee_contracts",
    "employee_right_to_work_records",
    "employee_visa_records",
    "compliance_reminders",
]

_IMMUTABLE_TENANT_TABLES = [
    "employee_employment_history",
    "employee_document_versions",
    "employee_contract_versions",
    "employee_compliance_history",
]


def upgrade() -> None:
    op.create_table(
        "employees",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("employee_code", sa.String(24), nullable=False),
        sa.Column("first_name", sa.String(80), nullable=False),
        sa.Column("last_name", sa.String(80), nullable=False),
        sa.Column("preferred_name", sa.String(80), nullable=True),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("phone", sa.String(30), nullable=True),
        sa.Column("date_of_birth", sa.Date(), nullable=True),
        sa.Column("profile_photo_key", sa.String(512), nullable=True),
        sa.Column("address_line_1", sa.String(200), nullable=False),
        sa.Column("address_line_2", sa.String(200), nullable=True),
        sa.Column("city", sa.String(80), nullable=False),
        sa.Column("postcode", sa.String(16), nullable=False),
        sa.Column("country", sa.String(2), nullable=False, server_default="GB"),
        sa.Column("emergency_contact_name", sa.String(120), nullable=False),
        sa.Column("emergency_contact_relationship", sa.String(60), nullable=False),
        sa.Column("emergency_contact_phone", sa.String(30), nullable=False),
        sa.Column("emergency_contact_email", sa.String(255), nullable=True),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column("location_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("manager_employee_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("status", sa.String(24), nullable=False, server_default="draft"),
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
            ["manager_employee_id", "business_id"],
            ["employees.id", "employees.business_id"],
            ondelete="RESTRICT",
        ),
        sa.UniqueConstraint("id", "business_id", name="uq_employees_id_business"),
        sa.UniqueConstraint("business_id", "employee_code", name="uq_employees_business_code"),
        sa.CheckConstraint(
            "status IN ('draft', 'active', 'on_leave', 'suspended', 'terminated', 'archived')",
            name="ck_employees_status",
        ),
    )
    op.create_index("ix_employees_business_id", "employees", ["business_id"])
    op.create_index("ix_employees_business_status", "employees", ["business_id", "status"])
    op.create_index(
        "ix_employees_business_name", "employees", ["business_id", "last_name", "first_name"]
    )

    op.create_table(
        "employee_employment_details",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("employee_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("employment_type", sa.String(30), nullable=False),
        sa.Column("job_title", sa.String(120), nullable=False),
        sa.Column("department", sa.String(80), nullable=True),
        sa.Column("location_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("probation_end_date", sa.Date(), nullable=True),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("working_hours_per_week", sa.Numeric(5, 2), nullable=True),
        sa.Column("working_pattern", sa.String(120), nullable=True),
        sa.Column("pay_amount", sa.Numeric(12, 2), nullable=True),
        sa.Column("pay_frequency", sa.String(20), nullable=True),
        sa.Column("manager_employee_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("employment_status", sa.String(24), nullable=False, server_default="active"),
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
            ["manager_employee_id", "business_id"],
            ["employees.id", "employees.business_id"],
            ondelete="RESTRICT",
        ),
        sa.UniqueConstraint("employee_id", name="uq_employment_details_employee"),
        sa.CheckConstraint(
            "employment_type IN "
            "('full_time', 'part_time', 'fixed_term', 'temporary', 'casual', 'zero_hours')",
            name="ck_employment_type",
        ),
        sa.CheckConstraint(
            "pay_frequency IS NULL OR pay_frequency IN ('hourly', 'weekly', 'monthly', 'annual')",
            name="ck_employment_pay_frequency",
        ),
        sa.CheckConstraint(
            "working_hours_per_week IS NULL OR "
            "(working_hours_per_week >= 0 AND working_hours_per_week <= 168)",
            name="ck_employment_hours",
        ),
        sa.CheckConstraint(
            "pay_amount IS NULL OR pay_amount >= 0",
            name="ck_employment_pay_amount",
        ),
        sa.CheckConstraint(
            "end_date IS NULL OR end_date >= start_date",
            name="ck_employment_dates",
        ),
    )
    op.create_index(
        "ix_employment_details_business_id", "employee_employment_details", ["business_id"]
    )
    op.create_index(
        "ix_employment_details_business_dept",
        "employee_employment_details",
        ["business_id", "department"],
    )

    op.create_table(
        "employee_employment_history",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("employee_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column(
            "changed_by_user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("change_summary", sa.String(255), nullable=False),
        sa.Column(
            "snapshot",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["employee_id", "business_id"],
            ["employees.id", "employees.business_id"],
            ondelete="RESTRICT",
        ),
    )
    op.create_index(
        "ix_employment_history_emp_created",
        "employee_employment_history",
        ["business_id", "employee_id", "created_at"],
    )

    op.create_table(
        "employee_documents",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("employee_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("category", sa.String(50), nullable=False),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("original_filename", sa.String(255), nullable=False),
        sa.Column("storage_key", sa.String(512), nullable=False, unique=True),
        sa.Column("mime_type", sa.String(100), nullable=False),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("sha256_checksum", sa.String(64), nullable=False),
        sa.Column("issue_date", sa.Date(), nullable=True),
        sa.Column("expiry_date", sa.Date(), nullable=True),
        sa.Column("current_version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("status", sa.String(24), nullable=False, server_default="active"),
        sa.Column(
            "uploaded_by_user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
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
        sa.UniqueConstraint("id", "business_id", name="uq_documents_id_business"),
        sa.CheckConstraint(
            "category IN ("
            "'employment_contract', 'right_to_work_evidence', 'visa_immigration_evidence', "
            "'identification', 'qualification_certificate', 'training_certificate', "
            "'emergency_contact_documentation', 'other_hr_document'"
            ")",
            name="ck_documents_category",
        ),
        sa.CheckConstraint("status IN ('active', 'archived')", name="ck_documents_status"),
        sa.CheckConstraint("file_size_bytes > 0", name="ck_documents_size"),
    )
    op.create_index("ix_documents_business_id", "employee_documents", ["business_id"])
    op.create_index(
        "ix_documents_business_emp_cat",
        "employee_documents",
        ["business_id", "employee_id", "category"],
    )
    op.create_index(
        "ix_documents_business_expiry", "employee_documents", ["business_id", "expiry_date"]
    )

    op.create_table(
        "employee_document_versions",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("document_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("original_filename", sa.String(255), nullable=False),
        sa.Column("storage_key", sa.String(512), nullable=False, unique=True),
        sa.Column("mime_type", sa.String(100), nullable=False),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("sha256_checksum", sa.String(64), nullable=False),
        sa.Column(
            "uploaded_by_user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["document_id", "business_id"],
            ["employee_documents.id", "employee_documents.business_id"],
            ondelete="RESTRICT",
        ),
        sa.UniqueConstraint("document_id", "version_number", name="uq_document_version_num"),
    )
    op.create_index(
        "ix_document_versions_doc",
        "employee_document_versions",
        ["business_id", "document_id"],
    )

    op.create_table(
        "employee_contracts",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("employee_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("contract_type", sa.String(30), nullable=False),
        sa.Column("contract_reference", sa.String(40), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("status", sa.String(24), nullable=False, server_default="draft"),
        sa.Column("current_version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column(
            "created_by_user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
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
        sa.UniqueConstraint("id", "business_id", name="uq_contracts_id_business"),
        sa.UniqueConstraint("business_id", "contract_reference", name="uq_contracts_business_ref"),
        sa.CheckConstraint(
            "contract_type IN ('permanent', 'fixed_term', 'temporary', 'casual', 'zero_hours')",
            name="ck_contracts_type",
        ),
        sa.CheckConstraint(
            "status IN ('draft', 'active', 'expired', 'superseded', 'archived')",
            name="ck_contracts_status",
        ),
        sa.CheckConstraint("end_date IS NULL OR end_date >= start_date", name="ck_contracts_dates"),
    )
    op.create_index("ix_contracts_business_id", "employee_contracts", ["business_id"])
    op.create_index(
        "ix_contracts_business_emp", "employee_contracts", ["business_id", "employee_id"]
    )
    op.create_index("ix_contracts_business_end", "employee_contracts", ["business_id", "end_date"])

    op.create_table(
        "employee_contract_versions",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("contract_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("document_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("notes", sa.String(500), nullable=True),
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
            ["contract_id", "business_id"],
            ["employee_contracts.id", "employee_contracts.business_id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["document_id", "business_id"],
            ["employee_documents.id", "employee_documents.business_id"],
            ondelete="RESTRICT",
        ),
        sa.UniqueConstraint("contract_id", "version_number", name="uq_contract_version_num"),
    )
    op.create_index(
        "ix_contract_versions_contract",
        "employee_contract_versions",
        ["business_id", "contract_id"],
    )

    op.create_table(
        "employee_right_to_work_records",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("employee_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("check_date", sa.Date(), nullable=False),
        sa.Column("check_method", sa.String(40), nullable=False),
        sa.Column("outcome", sa.String(40), nullable=False),
        sa.Column(
            "checked_by_user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("follow_up_date", sa.Date(), nullable=True),
        sa.Column("expiry_date", sa.Date(), nullable=True),
        sa.Column("evidence_document_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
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
            ["evidence_document_id", "business_id"],
            ["employee_documents.id", "employee_documents.business_id"],
            ondelete="RESTRICT",
        ),
        sa.UniqueConstraint("id", "business_id", name="uq_rtw_id_business"),
        sa.CheckConstraint(
            "check_method IN ('online_check', 'manual_document_check', 'other')",
            name="ck_rtw_method",
        ),
        sa.CheckConstraint(
            "outcome IN ("
            "'recorded_satisfactory', 'further_review_required', "
            "'unable_to_confirm', 'not_yet_checked'"
            ")",
            name="ck_rtw_outcome",
        ),
    )
    op.create_index("ix_rtw_business_id", "employee_right_to_work_records", ["business_id"])
    op.create_index(
        "ix_rtw_business_emp", "employee_right_to_work_records", ["business_id", "employee_id"]
    )
    op.create_index(
        "ix_rtw_business_followup",
        "employee_right_to_work_records",
        ["business_id", "follow_up_date"],
    )

    op.create_table(
        "employee_visa_records",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("employee_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("permission_category", sa.String(80), nullable=False),
        sa.Column("visa_type", sa.String(100), nullable=False),
        sa.Column("issue_date", sa.Date(), nullable=True),
        sa.Column("expiry_date", sa.Date(), nullable=False),
        sa.Column("review_date", sa.Date(), nullable=True),
        sa.Column("supporting_document_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("status", sa.String(24), nullable=False, server_default="active"),
        sa.Column("notes", sa.Text(), nullable=True),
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
            ["supporting_document_id", "business_id"],
            ["employee_documents.id", "employee_documents.business_id"],
            ondelete="RESTRICT",
        ),
        sa.UniqueConstraint("id", "business_id", name="uq_visa_id_business"),
        sa.CheckConstraint(
            "status IN ('active', 'expired', 'superseded', 'archived')",
            name="ck_visa_status",
        ),
    )
    op.create_index("ix_visa_business_id", "employee_visa_records", ["business_id"])
    op.create_index("ix_visa_business_emp", "employee_visa_records", ["business_id", "employee_id"])
    op.create_index(
        "ix_visa_business_expiry", "employee_visa_records", ["business_id", "expiry_date"]
    )

    op.create_table(
        "employee_compliance_history",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("employee_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("record_type", sa.String(30), nullable=False),
        sa.Column("record_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("action", sa.String(40), nullable=False),
        sa.Column(
            "changed_by_user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("summary", sa.String(255), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["employee_id", "business_id"],
            ["employees.id", "employees.business_id"],
            ondelete="RESTRICT",
        ),
        sa.CheckConstraint(
            "record_type IN ('right_to_work', 'visa_record')",
            name="ck_compliance_hist_type",
        ),
    )
    op.create_index(
        "ix_compliance_history_emp_created",
        "employee_compliance_history",
        ["business_id", "employee_id", "created_at"],
    )

    op.create_table(
        "compliance_reminders",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("employee_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("reminder_type", sa.String(40), nullable=False),
        sa.Column("related_entity_type", sa.String(40), nullable=True),
        sa.Column("related_entity_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("due_date", sa.Date(), nullable=False),
        sa.Column("priority", sa.String(20), nullable=False, server_default="medium"),
        sa.Column("status", sa.String(24), nullable=False, server_default="pending"),
        sa.Column(
            "assigned_to_user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "completed_by_user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("completion_notes", sa.Text(), nullable=True),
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
            "reminder_type IN ("
            "'right_to_work_follow_up', 'visa_expiry', 'contract_expiry', "
            "'document_expiry', 'general_compliance'"
            ")",
            name="ck_reminders_type",
        ),
        sa.CheckConstraint(
            "priority IN ('low', 'medium', 'high', 'urgent')",
            name="ck_reminders_priority",
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'in_progress', 'completed', 'dismissed')",
            name="ck_reminders_status",
        ),
    )
    op.create_index("ix_reminders_business_id", "compliance_reminders", ["business_id"])
    op.create_index(
        "ix_reminders_business_status_due",
        "compliance_reminders",
        ["business_id", "status", "due_date"],
    )
    op.create_index(
        "ix_reminders_business_emp", "compliance_reminders", ["business_id", "employee_id"]
    )

    _seed_phase3_permissions()
    _apply_phase3_rls()


def _seed_phase3_permissions() -> None:
    new_perms = [
        ("employee.salary.read", "employees", "View employee salary and pay details"),
        ("employee.salary.update", "employees", "Update employee salary and pay details"),
        ("contract.read", "contracts", "View employment contracts and versions"),
        ("contract.update", "contracts", "Create, version, and archive contracts"),
        ("document.read", "documents", "View and download employee documents"),
        ("document.upload", "documents", "Upload employee documents and versions"),
        ("document.archive", "documents", "Archive employee documents"),
        ("reminder.read", "reminders", "View compliance reminders"),
        ("reminder.manage", "reminders", "Create, assign, and complete reminders"),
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

    for perm_code in perm_ids:
        pid = perm_ids[perm_code]
        op.execute(
            f"INSERT INTO role_permissions (role_id, permission_id) "
            f"SELECT id, '{pid}'::uuid FROM roles WHERE code = 'business_admin' "
            f"ON CONFLICT DO NOTHING;"
        )

    manager_perms = [
        "contract.read",
        "document.read",
        "document.upload",
        "reminder.read",
        "reminder.manage",
    ]
    for perm_code in manager_perms:
        pid = perm_ids[perm_code]
        op.execute(
            f"INSERT INTO role_permissions (role_id, permission_id) "
            f"SELECT id, '{pid}'::uuid FROM roles WHERE code = 'manager' "
            f"ON CONFLICT DO NOTHING;"
        )


def _apply_phase3_rls() -> None:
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
        "'employee.salary.read', 'employee.salary.update', 'contract.read', 'contract.update', "
        "'document.read', 'document.upload', 'document.archive', 'reminder.read', 'reminder.manage'"
        ");"
    )

    op.drop_table("compliance_reminders")
    op.drop_table("employee_compliance_history")
    op.drop_table("employee_visa_records")
    op.drop_table("employee_right_to_work_records")
    op.drop_table("employee_contract_versions")
    op.drop_table("employee_contracts")
    op.drop_table("employee_document_versions")
    op.drop_table("employee_documents")
    op.drop_table("employee_employment_history")
    op.drop_table("employee_employment_details")
    op.drop_table("employees")
