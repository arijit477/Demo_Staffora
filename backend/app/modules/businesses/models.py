"""Business tenant, location, and membership ORM models."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    SmallInteger,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TenantMixin, TimestampMixin, UUIDPrimaryKeyMixin


class Business(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Root tenant entity representing a UK SMB customer."""

    __tablename__ = "businesses"
    __table_args__ = (
        CheckConstraint(
            "status IN ('trialing', 'active', 'suspended', 'archived')",
            name="ck_businesses_status",
        ),
        CheckConstraint(
            "holiday_year_start_month BETWEEN 1 AND 12",
            name="ck_businesses_holiday_month",
        ),
    )

    name: Mapped[str] = mapped_column(String(160), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    business_type: Mapped[str] = mapped_column(String(60), nullable=False)
    business_email: Mapped[str] = mapped_column(String(255), nullable=False)
    contact_number: Mapped[str | None] = mapped_column(String(30), nullable=True)
    address_line_1: Mapped[str] = mapped_column(String(200), nullable=False)
    city: Mapped[str | None] = mapped_column(String(80), nullable=True)
    postcode: Mapped[str] = mapped_column(String(16), nullable=False)
    country: Mapped[str] = mapped_column(String(2), nullable=False, default="GB")
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="Europe/London")
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="active")
    holiday_year_start_month: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=4)


class BusinessLocation(UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """Physical trading location/branch belonging to a business."""

    __tablename__ = "business_locations"
    __table_args__ = (
        ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        UniqueConstraint("business_id", "name", name="uq_business_locations_business_name"),
        UniqueConstraint("id", "business_id", name="uq_business_locations_id_business"),
    )

    name: Mapped[str] = mapped_column(String(120), nullable=False)
    address_line_1: Mapped[str] = mapped_column(String(200), nullable=False)
    city: Mapped[str] = mapped_column(String(80), nullable=False)
    postcode: Mapped[str] = mapped_column(String(16), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class UserBusinessMembership(UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """Scoped membership linking a user to a business with a specific role."""

    __tablename__ = "user_business_memberships"
    __table_args__ = (
        ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        UniqueConstraint("user_id", "business_id", name="uq_memberships_user_business"),
        CheckConstraint(
            "status IN ('invited', 'active', 'suspended', 'revoked')",
            name="ck_memberships_status",
        ),
        Index("ix_memberships_business_status", "business_id", "status"),
    )

    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    role_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("roles.id", ondelete="RESTRICT"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="active")
    invited_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    joined_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
