"""Workforce settings, shift scheduling, and employee availability ORM models."""

from datetime import date, datetime, time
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
    SmallInteger,
    String,
    Time,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TenantMixin, TimestampMixin, UUIDPrimaryKeyMixin


class WorkforceSettings(UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """Configurable tenant-scoped scheduling, attendance, and leave settings."""

    __tablename__ = "workforce_settings"
    __table_args__ = (
        ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        UniqueConstraint("business_id", name="uq_workforce_settings_business"),
        CheckConstraint("week_start_day BETWEEN 0 AND 6", name="ck_wf_week_start"),
        CheckConstraint("max_weekly_hours > 0 AND max_weekly_hours <= 168", name="ck_wf_max_hrs"),
        CheckConstraint(
            "late_grace_minutes >= 0 AND late_grace_minutes <= 120", name="ck_wf_grace"
        ),
        CheckConstraint("leave_year_start_month BETWEEN 1 AND 12", name="ck_wf_leave_year_month"),
    )

    default_timezone: Mapped[str] = mapped_column(
        String(64), nullable=False, default="Europe/London"
    )
    week_start_day: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    max_weekly_hours: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False, default=Decimal("48.00")
    )
    min_rest_hours_between_shifts: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False, default=Decimal("11.00")
    )
    max_shift_duration_hours: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False, default=Decimal("12.00")
    )
    default_break_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=30)
    publish_notice_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=24)
    late_grace_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    allow_multiple_breaks: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    leave_year_start_month: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=4)


class Shift(UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """Tenant-scoped scheduled shift (UTC timestamps; supports midnight crossover)."""

    __tablename__ = "shifts"
    __table_args__ = (
        ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        ForeignKeyConstraint(
            ["location_id", "business_id"],
            ["business_locations.id", "business_locations.business_id"],
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["employee_id", "business_id"],
            ["employees.id", "employees.business_id"],
            ondelete="RESTRICT",
        ),
        UniqueConstraint("id", "business_id", name="uq_shifts_id_business"),
        CheckConstraint(
            "shift_type IN ('regular', 'opening', 'closing', 'split', 'custom')",
            name="ck_shifts_type",
        ),
        CheckConstraint(
            "status IN ("
            "'draft', 'published', 'confirmed', 'in_progress', 'completed', 'cancelled', 'missed'"
            ")",
            name="ck_shifts_status",
        ),
        CheckConstraint("ends_at > starts_at", name="ck_shifts_window"),
        CheckConstraint("break_minutes >= 0 AND break_minutes <= 240", name="ck_shifts_break"),
        Index("ix_shifts_business_window", "business_id", "starts_at", "ends_at"),
        Index("ix_shifts_business_emp_window", "business_id", "employee_id", "starts_at"),
    )

    location_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    employee_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    shift_type: Mapped[str] = mapped_column(String(24), nullable=False, default="regular")
    role_label: Mapped[str] = mapped_column(String(80), nullable=False)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    break_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="draft")
    notes: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_by_user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class EmployeeAvailability(UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """Employee availability preferences and temporary unavailability."""

    __tablename__ = "employee_availability"
    __table_args__ = (
        ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        ForeignKeyConstraint(
            ["employee_id", "business_id"],
            ["employees.id", "employees.business_id"],
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "day_of_week IS NULL OR (day_of_week BETWEEN 0 AND 6)", name="ck_avail_dow"
        ),
        Index("ix_availability_business_emp", "business_id", "employee_id"),
    )

    employee_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    day_of_week: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    specific_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_available: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    preferred_start_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    preferred_end_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    effective_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    notes: Mapped[str | None] = mapped_column(String(300), nullable=True)
