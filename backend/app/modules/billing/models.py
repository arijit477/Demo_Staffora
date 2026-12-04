"""SQLAlchemy ORM models for SaaS billing, plans, subscriptions, invoices, and Stripe events."""

from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TenantMixin, TimestampMixin, UUIDPrimaryKeyMixin


class SubscriptionPlan(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Configurable SaaS subscription plan catalogue (platform-wide)."""

    __tablename__ = "subscription_plans"
    __table_args__ = (
        UniqueConstraint("code", name="uq_subscription_plans_code"),
        CheckConstraint("monthly_price_gbp >= 0", name="ck_plan_monthly_nonneg"),
        CheckConstraint("annual_price_gbp >= 0", name="ck_plan_annual_nonneg"),
        CheckConstraint("employee_limit >= 1", name="ck_plan_emp_limit_pos"),
        CheckConstraint("location_limit >= 1", name="ck_plan_loc_limit_pos"),
    )

    code: Mapped[str] = mapped_column(String(40), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    monthly_price_gbp: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    annual_price_gbp: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="GBP")
    employee_limit: Mapped[int] = mapped_column(Integer, nullable=False, default=15)
    location_limit: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    feature_entitlements: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    stripe_product_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    stripe_monthly_price_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    stripe_annual_price_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_test_plan: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class BillingCustomer(UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """One-to-one mapping between a Staffora business and its Stripe customer ID."""

    __tablename__ = "billing_customers"
    __table_args__ = (
        UniqueConstraint("business_id", name="uq_billing_customers_business"),
        UniqueConstraint("stripe_customer_id", name="uq_billing_customers_stripe_id"),
    )

    stripe_customer_id: Mapped[str] = mapped_column(String(120), nullable=False)
    billing_email: Mapped[str] = mapped_column(String(255), nullable=False)


class BusinessSubscription(UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """Synchronized subscription state for a business tenant."""

    __tablename__ = "business_subscriptions"
    __table_args__ = (
        UniqueConstraint("business_id", name="uq_business_subscriptions_business"),
        UniqueConstraint("stripe_subscription_id", name="uq_business_subscriptions_stripe_id"),
        CheckConstraint(
            "status IN ('trialing','active','past_due','cancelled','incomplete','unpaid','paused')",
            name="ck_business_sub_status",
        ),
        CheckConstraint(
            "billing_interval IN ('monthly','annual')",
            name="ck_business_sub_interval",
        ),
    )

    plan_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("subscription_plans.id", ondelete="RESTRICT"), nullable=False
    )
    billing_customer_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("billing_customers.id", ondelete="SET NULL"), nullable=True
    )
    stripe_subscription_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="trialing")
    billing_interval: Mapped[str] = mapped_column(String(16), nullable=False, default="monthly")
    current_period_start: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    current_period_end: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    cancel_at_period_end: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_event_created_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class BillingInvoice(UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """Synchronized Stripe invoice metadata (no payment card secrets)."""

    __tablename__ = "billing_invoices"
    __table_args__ = (
        UniqueConstraint("stripe_invoice_id", name="uq_billing_invoices_stripe_id"),
        Index("ix_billing_invoices_business_created", "business_id", "created_at"),
    )

    subscription_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("business_subscriptions.id", ondelete="SET NULL"),
        nullable=True,
    )
    stripe_invoice_id: Mapped[str] = mapped_column(String(120), nullable=False)
    invoice_number: Mapped[str | None] = mapped_column(String(80), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    amount_due_pence: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    amount_paid_pence: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="GBP")
    hosted_invoice_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    invoice_pdf_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    period_start: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    period_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SubscriptionHistory(UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """Immutable log of subscription lifecycle and plan transitions."""

    __tablename__ = "subscription_history"
    __table_args__ = (
        Index("ix_subscription_history_business_created", "business_id", "created_at"),
    )

    subscription_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("business_subscriptions.id", ondelete="SET NULL"),
        nullable=True,
    )
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    previous_status: Mapped[str | None] = mapped_column(String(24), nullable=True)
    new_status: Mapped[str | None] = mapped_column(String(24), nullable=True)
    previous_plan_code: Mapped[str | None] = mapped_column(String(40), nullable=True)
    new_plan_code: Mapped[str | None] = mapped_column(String(40), nullable=True)
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="api")
    notes: Mapped[str | None] = mapped_column(String(255), nullable=True)


class BillingEvent(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Idempotent Stripe webhook event ledger."""

    __tablename__ = "billing_events"
    __table_args__ = (
        UniqueConstraint("stripe_event_id", name="uq_billing_events_stripe_id"),
        Index("ix_billing_events_business_status", "business_id", "status"),
    )

    stripe_event_id: Mapped[str] = mapped_column(String(120), nullable=False)
    event_type: Mapped[str] = mapped_column(String(100), nullable=False)
    event_created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    business_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("businesses.id", ondelete="SET NULL"), nullable=True
    )
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="received")
    error_message: Mapped[str | None] = mapped_column(String(500), nullable=True)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    payload_summary: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
