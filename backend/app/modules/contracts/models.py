"""Employment contract and version history ORM models."""

from datetime import date, datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TenantMixin, TimestampMixin, UUIDPrimaryKeyMixin


class EmployeeContract(UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """Tenant-scoped employment contract metadata."""

    __tablename__ = "employee_contracts"
    __table_args__ = (
        ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        ForeignKeyConstraint(
            ["employee_id", "business_id"],
            ["employees.id", "employees.business_id"],
            ondelete="RESTRICT",
        ),
        UniqueConstraint("id", "business_id", name="uq_contracts_id_business"),
        UniqueConstraint("business_id", "contract_reference", name="uq_contracts_business_ref"),
        CheckConstraint(
            "contract_type IN ('permanent', 'fixed_term', 'temporary', 'casual', 'zero_hours')",
            name="ck_contracts_type",
        ),
        CheckConstraint(
            "status IN ('draft', 'active', 'expired', 'superseded', 'archived')",
            name="ck_contracts_status",
        ),
        CheckConstraint("end_date IS NULL OR end_date >= start_date", name="ck_contracts_dates"),
        Index("ix_contracts_business_emp", "business_id", "employee_id"),
        Index("ix_contracts_business_end", "business_id", "end_date"),
    )

    employee_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    contract_type: Mapped[str] = mapped_column(String(30), nullable=False)
    contract_reference: Mapped[str] = mapped_column(String(40), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="draft")
    current_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_by_user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )


class EmployeeContractVersion(UUIDPrimaryKeyMixin, TenantMixin, Base):
    """Immutable version history entry for an employment contract."""

    __tablename__ = "employee_contract_versions"
    __table_args__ = (
        ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        ForeignKeyConstraint(
            ["contract_id", "business_id"],
            ["employee_contracts.id", "employee_contracts.business_id"],
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["document_id", "business_id"],
            ["employee_documents.id", "employee_documents.business_id"],
            ondelete="RESTRICT",
        ),
        UniqueConstraint("contract_id", "version_number", name="uq_contract_version_num"),
        Index("ix_contract_versions_contract", "business_id", "contract_id"),
    )

    contract_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    document_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_by_user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
