"""Employee profile, employment details, and employment history ORM models."""

from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import (
    JSON,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Numeric,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TenantMixin, TimestampMixin, UUIDPrimaryKeyMixin


class Employee(UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """Tenant-scoped employee profile."""

    __tablename__ = "employees"
    __table_args__ = (
        ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        ForeignKeyConstraint(
            ["location_id", "business_id"],
            ["business_locations.id", "business_locations.business_id"],
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["manager_employee_id", "business_id"],
            ["employees.id", "employees.business_id"],
            ondelete="RESTRICT",
        ),
        UniqueConstraint("id", "business_id", name="uq_employees_id_business"),
        UniqueConstraint("business_id", "employee_code", name="uq_employees_business_code"),
        CheckConstraint(
            "status IN ('draft', 'active', 'on_leave', 'suspended', 'terminated', 'archived')",
            name="ck_employees_status",
        ),
        Index("ix_employees_business_status", "business_id", "status"),
        Index("ix_employees_business_name", "business_id", "last_name", "first_name"),
    )

    employee_code: Mapped[str] = mapped_column(String(24), nullable=False)
    first_name: Mapped[str] = mapped_column(String(80), nullable=False)
    last_name: Mapped[str] = mapped_column(String(80), nullable=False)
    preferred_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    date_of_birth: Mapped[date | None] = mapped_column(Date, nullable=True)
    profile_photo_key: Mapped[str | None] = mapped_column(String(512), nullable=True)

    address_line_1: Mapped[str] = mapped_column(String(200), nullable=False)
    address_line_2: Mapped[str | None] = mapped_column(String(200), nullable=True)
    city: Mapped[str] = mapped_column(String(80), nullable=False)
    postcode: Mapped[str] = mapped_column(String(16), nullable=False)
    country: Mapped[str] = mapped_column(String(2), nullable=False, default="GB")

    emergency_contact_name: Mapped[str] = mapped_column(String(120), nullable=False)
    emergency_contact_relationship: Mapped[str] = mapped_column(String(60), nullable=False)
    emergency_contact_phone: Mapped[str] = mapped_column(String(30), nullable=False)
    emergency_contact_email: Mapped[str | None] = mapped_column(String(255), nullable=True)

    user_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=True
    )
    location_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    manager_employee_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="draft")


class EmployeeEmploymentDetails(UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """Structured employment terms and pay details (1:1 per employee)."""

    __tablename__ = "employee_employment_details"
    __table_args__ = (
        ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        ForeignKeyConstraint(
            ["employee_id", "business_id"],
            ["employees.id", "employees.business_id"],
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["location_id", "business_id"],
            ["business_locations.id", "business_locations.business_id"],
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["manager_employee_id", "business_id"],
            ["employees.id", "employees.business_id"],
            ondelete="RESTRICT",
        ),
        UniqueConstraint("employee_id", name="uq_employment_details_employee"),
        CheckConstraint(
            "employment_type IN "
            "('full_time', 'part_time', 'fixed_term', 'temporary', 'casual', 'zero_hours')",
            name="ck_employment_type",
        ),
        CheckConstraint(
            "pay_frequency IS NULL OR pay_frequency IN ('hourly', 'weekly', 'monthly', 'annual')",
            name="ck_employment_pay_frequency",
        ),
        CheckConstraint(
            "working_hours_per_week IS NULL OR "
            "(working_hours_per_week >= 0 AND working_hours_per_week <= 168)",
            name="ck_employment_hours",
        ),
        CheckConstraint(
            "pay_amount IS NULL OR pay_amount >= 0",
            name="ck_employment_pay_amount",
        ),
        CheckConstraint(
            "end_date IS NULL OR end_date >= start_date",
            name="ck_employment_dates",
        ),
        Index("ix_employment_details_business_dept", "business_id", "department"),
    )

    employee_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    employment_type: Mapped[str] = mapped_column(String(30), nullable=False)
    job_title: Mapped[str] = mapped_column(String(120), nullable=False)
    department: Mapped[str | None] = mapped_column(String(80), nullable=True)
    location_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    probation_end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    working_hours_per_week: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    working_pattern: Mapped[str | None] = mapped_column(String(120), nullable=True)
    pay_amount: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    pay_frequency: Mapped[str | None] = mapped_column(String(20), nullable=True)
    manager_employee_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    employment_status: Mapped[str] = mapped_column(String(24), nullable=False, default="active")


class EmployeeEmploymentHistory(UUIDPrimaryKeyMixin, TenantMixin, Base):
    """Immutable append-only history of employment detail updates."""

    __tablename__ = "employee_employment_history"
    __table_args__ = (
        ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        ForeignKeyConstraint(
            ["employee_id", "business_id"],
            ["employees.id", "employees.business_id"],
            ondelete="RESTRICT",
        ),
        Index("ix_employment_history_emp_created", "business_id", "employee_id", "created_at"),
    )

    employee_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    changed_by_user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    change_summary: Mapped[str] = mapped_column(String(255), nullable=False)
    snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=dict
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
