"""Right-to-work, visa records, and compliance history ORM models."""

from datetime import date, datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TenantMixin, TimestampMixin, UUIDPrimaryKeyMixin


class EmployeeRightToWorkRecord(UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """Business-recorded right-to-work check (not a legal Home Office determination)."""

    __tablename__ = "employee_right_to_work_records"
    __table_args__ = (
        ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        ForeignKeyConstraint(
            ["employee_id", "business_id"],
            ["employees.id", "employees.business_id"],
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["evidence_document_id", "business_id"],
            ["employee_documents.id", "employee_documents.business_id"],
            ondelete="RESTRICT",
        ),
        UniqueConstraint("id", "business_id", name="uq_rtw_id_business"),
        CheckConstraint(
            "check_method IN ('online_check', 'manual_document_check', 'other')",
            name="ck_rtw_method",
        ),
        CheckConstraint(
            "outcome IN ("
            "'recorded_satisfactory', 'further_review_required', "
            "'unable_to_confirm', 'not_yet_checked'"
            ")",
            name="ck_rtw_outcome",
        ),
        Index("ix_rtw_business_emp", "business_id", "employee_id"),
        Index("ix_rtw_business_followup", "business_id", "follow_up_date"),
    )

    employee_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    check_date: Mapped[date] = mapped_column(Date, nullable=False)
    check_method: Mapped[str] = mapped_column(String(40), nullable=False)
    outcome: Mapped[str] = mapped_column(String(40), nullable=False)
    checked_by_user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    follow_up_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    evidence_document_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class EmployeeVisaRecord(UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """Business-recorded visa or immigration permission record."""

    __tablename__ = "employee_visa_records"
    __table_args__ = (
        ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        ForeignKeyConstraint(
            ["employee_id", "business_id"],
            ["employees.id", "employees.business_id"],
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["supporting_document_id", "business_id"],
            ["employee_documents.id", "employee_documents.business_id"],
            ondelete="RESTRICT",
        ),
        UniqueConstraint("id", "business_id", name="uq_visa_id_business"),
        CheckConstraint(
            "status IN ('active', 'expired', 'superseded', 'archived')",
            name="ck_visa_status",
        ),
        Index("ix_visa_business_emp", "business_id", "employee_id"),
        Index("ix_visa_business_expiry", "business_id", "expiry_date"),
    )

    employee_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    permission_category: Mapped[str] = mapped_column(String(80), nullable=False)
    visa_type: Mapped[str] = mapped_column(String(100), nullable=False)
    issue_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    expiry_date: Mapped[date] = mapped_column(Date, nullable=False)
    review_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    supporting_document_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="active")
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class EmployeeComplianceHistory(UUIDPrimaryKeyMixin, TenantMixin, Base):
    """Immutable history of RTW and visa record changes."""

    __tablename__ = "employee_compliance_history"
    __table_args__ = (
        ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        ForeignKeyConstraint(
            ["employee_id", "business_id"],
            ["employees.id", "employees.business_id"],
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "record_type IN ('right_to_work', 'visa_record')",
            name="ck_compliance_hist_type",
        ),
        Index(
            "ix_compliance_history_emp_created",
            "business_id",
            "employee_id",
            "created_at",
        ),
    )

    employee_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    record_type: Mapped[str] = mapped_column(String(30), nullable=False)
    record_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    action: Mapped[str] = mapped_column(String(40), nullable=False)
    changed_by_user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    summary: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
