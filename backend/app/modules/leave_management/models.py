"""Leave types, requests, decisions, balances, and balance transactions ORM models."""

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TenantMixin, TimestampMixin, UUIDPrimaryKeyMixin


class LeaveType(UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """Configurable tenant-scoped leave types."""

    __tablename__ = "leave_types"
    __table_args__ = (
        ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        UniqueConstraint("id", "business_id", name="uq_leave_types_id_business"),
        UniqueConstraint("business_id", "code", name="uq_leave_types_business_code"),
    )

    code: Mapped[str] = mapped_column(String(40), nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    is_paid: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    deducts_balance: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class LeaveRequest(UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """Employee leave request with explicit status lifecycle."""

    __tablename__ = "leave_requests"
    __table_args__ = (
        ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        ForeignKeyConstraint(
            ["employee_id", "business_id"],
            ["employees.id", "employees.business_id"],
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["leave_type_id", "business_id"],
            ["leave_types.id", "leave_types.business_id"],
            ondelete="RESTRICT",
        ),
        UniqueConstraint("id", "business_id", name="uq_leave_requests_id_business"),
        CheckConstraint("end_date >= start_date", name="ck_leave_req_dates"),
        CheckConstraint("total_days > 0", name="ck_leave_req_days"),
        CheckConstraint(
            "status IN ('draft', 'pending', 'approved', 'rejected', 'cancelled')",
            name="ck_leave_req_status",
        ),
        Index("ix_leave_requests_business_dates", "business_id", "start_date", "end_date"),
        Index("ix_leave_requests_business_status", "business_id", "status"),
    )

    employee_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    leave_type_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    is_partial_day: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    total_days: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="pending")
    reviewed_by_user_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class LeaveDecision(UUIDPrimaryKeyMixin, TenantMixin, Base):
    """Immutable decision history for leave requests."""

    __tablename__ = "leave_decisions"
    __table_args__ = (
        ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        ForeignKeyConstraint(
            ["leave_request_id", "business_id"],
            ["leave_requests.id", "leave_requests.business_id"],
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "decision IN ('approved', 'rejected', 'cancelled')",
            name="ck_leave_decision_val",
        ),
        Index("ix_leave_decisions_req", "business_id", "leave_request_id"),
    )

    leave_request_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    decision: Mapped[str] = mapped_column(String(24), nullable=False)
    decision_notes: Mapped[str | None] = mapped_column(String(500), nullable=True)
    decided_by_user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class EmployeeLeaveBalance(UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """Configurable per-employee, per-leave-type, per-year leave balance."""

    __tablename__ = "employee_leave_balances"
    __table_args__ = (
        ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        ForeignKeyConstraint(
            ["employee_id", "business_id"],
            ["employees.id", "employees.business_id"],
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["leave_type_id", "business_id"],
            ["leave_types.id", "leave_types.business_id"],
            ondelete="RESTRICT",
        ),
        UniqueConstraint("id", "business_id", name="uq_leave_balances_id_business"),
        UniqueConstraint(
            "business_id",
            "employee_id",
            "leave_type_id",
            "leave_year",
            name="uq_leave_balance_emp_type_year",
        ),
        CheckConstraint("unit IN ('days', 'hours')", name="ck_leave_balance_unit"),
        CheckConstraint("entitled_amount >= 0 AND used_amount >= 0", name="ck_leave_balance_vals"),
    )

    employee_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    leave_type_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    leave_year: Mapped[int] = mapped_column(Integer, nullable=False)
    unit: Mapped[str] = mapped_column(String(16), nullable=False, default="days")
    entitled_amount: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    carried_over_amount: Mapped[Decimal] = mapped_column(
        Numeric(6, 2), nullable=False, default=Decimal("0.00")
    )
    used_amount: Mapped[Decimal] = mapped_column(
        Numeric(6, 2), nullable=False, default=Decimal("0.00")
    )


class LeaveBalanceTransaction(UUIDPrimaryKeyMixin, TenantMixin, Base):
    """Immutable ledger of leave balance deductions and adjustments."""

    __tablename__ = "leave_balance_transactions"
    __table_args__ = (
        ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        ForeignKeyConstraint(
            ["leave_balance_id", "business_id"],
            ["employee_leave_balances.id", "employee_leave_balances.business_id"],
            ondelete="RESTRICT",
        ),
        Index("ix_leave_tx_balance", "business_id", "leave_balance_id"),
    )

    leave_balance_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    leave_request_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    delta_amount: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    reason: Mapped[str] = mapped_column(String(255), nullable=False)
    created_by_user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
