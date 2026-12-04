"""Attendance sessions, breaks, and immutable correction history ORM models."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TenantMixin, TimestampMixin, UUIDPrimaryKeyMixin


class AttendanceSession(UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """Server-timestamped attendance session with partial unique active-session lock."""

    __tablename__ = "attendance_sessions"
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
            ["shift_id", "business_id"],
            ["shifts.id", "shifts.business_id"],
            ondelete="RESTRICT",
        ),
        UniqueConstraint("id", "business_id", name="uq_attendance_id_business"),
        CheckConstraint(
            "status IN ("
            "'not_started', 'present', 'late', 'on_break', 'completed', "
            "'absent', 'incomplete', 'pending_review'"
            ")",
            name="ck_attendance_status",
        ),
        CheckConstraint(
            "clock_out_at IS NULL OR clock_out_at >= clock_in_at", name="ck_attendance_window"
        ),
        Index(
            "uq_attendance_active_employee",
            "business_id",
            "employee_id",
            unique=True,
            sqlite_where=text("clock_out_at IS NULL"),
            postgresql_where=text("clock_out_at IS NULL"),
        ),
        Index("ix_attendance_business_clockin", "business_id", "clock_in_at"),
    )

    employee_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    location_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    shift_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    clock_in_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    clock_out_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    original_clock_in_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    original_clock_out_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="present")
    notes: Mapped[str | None] = mapped_column(String(500), nullable=True)


class AttendanceBreak(UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """Break intervals recorded within an attendance session."""

    __tablename__ = "attendance_breaks"
    __table_args__ = (
        ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        ForeignKeyConstraint(
            ["attendance_session_id", "business_id"],
            ["attendance_sessions.id", "attendance_sessions.business_id"],
            ondelete="RESTRICT",
        ),
        CheckConstraint("ended_at IS NULL OR ended_at >= started_at", name="ck_break_window"),
        Index("ix_breaks_session", "business_id", "attendance_session_id"),
    )

    attendance_session_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    original_started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    original_ended_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    is_paid: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class AttendanceCorrection(UUIDPrimaryKeyMixin, TenantMixin, Base):
    """Immutable audit trail of manager corrections to attendance or break timestamps."""

    __tablename__ = "attendance_corrections"
    __table_args__ = (
        ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        ForeignKeyConstraint(
            ["attendance_session_id", "business_id"],
            ["attendance_sessions.id", "attendance_sessions.business_id"],
            ondelete="RESTRICT",
        ),
        Index("ix_corrections_session", "business_id", "attendance_session_id"),
    )

    attendance_session_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    break_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    field_name: Mapped[str] = mapped_column(String(50), nullable=False)
    original_value: Mapped[str | None] = mapped_column(String(100), nullable=True)
    corrected_value: Mapped[str] = mapped_column(String(100), nullable=False)
    reason: Mapped[str] = mapped_column(String(500), nullable=False)
    corrected_by_user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
