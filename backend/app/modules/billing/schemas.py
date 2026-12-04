"""Pydantic v2 schemas for SaaS billing, plans, subscriptions, invoices, and webhooks."""

from datetime import datetime
from decimal import Decimal
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class SubscriptionPlanResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    code: str
    name: str
    description: str | None
    monthly_price_gbp: Decimal
    annual_price_gbp: Decimal
    currency: str
    employee_limit: int
    location_limit: int
    feature_entitlements: dict[str, Any]
    stripe_product_id: str | None
    stripe_monthly_price_id: str | None
    stripe_annual_price_id: str | None
    is_active: bool
    is_test_plan: bool


class BusinessSubscriptionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    business_id: UUID
    plan_id: UUID
    plan_code: str
    plan_name: str
    status: str
    billing_interval: str
    current_period_start: datetime | None
    current_period_end: datetime | None
    cancel_at_period_end: bool
    cancelled_at: datetime | None
    employee_limit: int
    location_limit: int
    feature_entitlements: dict[str, Any]
    is_test_mode: bool


class CheckoutSessionRequest(BaseModel):
    plan_code: str = Field(min_length=2, max_length=40)
    billing_interval: Literal["monthly", "annual"] = "monthly"
    success_url: str | None = None
    cancel_url: str | None = None


class CheckoutSessionResponse(BaseModel):
    checkout_session_id: str
    checkout_url: str
    stripe_customer_id: str
    mode: Literal["stripe", "test_mock"]


class BillingPortalResponse(BaseModel):
    portal_url: str
    mode: Literal["stripe", "test_mock"]


class ChangePlanRequest(BaseModel):
    plan_code: str = Field(min_length=2, max_length=40)
    billing_interval: Literal["monthly", "annual"] = "monthly"


class CancelSubscriptionRequest(BaseModel):
    at_period_end: bool = True
    reason: str | None = Field(default=None, max_length=255)


class BillingInvoiceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    stripe_invoice_id: str
    invoice_number: str | None
    status: str
    amount_due_pence: int
    amount_paid_pence: int
    currency: str
    hosted_invoice_url: str | None
    invoice_pdf_url: str | None
    period_start: datetime | None
    period_end: datetime | None
    paid_at: datetime | None
    created_at: datetime


class SubscriptionHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    action: str
    previous_status: str | None
    new_status: str | None
    previous_plan_code: str | None
    new_plan_code: str | None
    source: str
    notes: str | None
    created_at: datetime


class WebhookAckResponse(BaseModel):
    received: bool
    event_id: str
    status: str
