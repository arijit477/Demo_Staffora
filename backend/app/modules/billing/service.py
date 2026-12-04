"""Business logic for Stripe billing, plan catalogue, subscriptions, and webhooks."""

import json
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import TenantContext
from app.core.config import get_settings
from app.core.exceptions import ConflictError, NotFoundError, ValidationError
from app.modules.audit.service import record_audit_event
from app.modules.billing.models import (
    BillingCustomer,
    BillingEvent,
    BillingInvoice,
    BusinessSubscription,
    SubscriptionHistory,
    SubscriptionPlan,
)
from app.modules.billing.schemas import (
    BillingPortalResponse,
    BusinessSubscriptionResponse,
    CancelSubscriptionRequest,
    ChangePlanRequest,
    CheckoutSessionRequest,
    CheckoutSessionResponse,
)
from app.modules.billing.stripe_client import StripeGateway, verify_stripe_webhook_signature

# Development/test plan catalogue only. Production pricing requires business approval.
TEST_PLANS: list[dict[str, Any]] = [
    {
        "code": "starter_test",
        "name": "Starter (Test Plan)",
        "description": "Development/test tier for single-site UK SMBs (pricing pending approval).",
        "monthly_price_gbp": Decimal("0.00"),
        "annual_price_gbp": Decimal("0.00"),
        "employee_limit": 15,
        "location_limit": 1,
        "feature_entitlements": {
            "workforce": True,
            "compliance": True,
            "sms_notifications": False,
        },
        "stripe_product_id": "prod_test_starter",
        "stripe_monthly_price_id": "price_test_starter_monthly",
        "stripe_annual_price_id": "price_test_starter_annual",
    },
    {
        "code": "growth_test",
        "name": "Growth (Test Plan)",
        "description": "Development/test tier for growing hospitality & salon teams.",
        "monthly_price_gbp": Decimal("29.00"),
        "annual_price_gbp": Decimal("290.00"),
        "employee_limit": 50,
        "location_limit": 3,
        "feature_entitlements": {
            "workforce": True,
            "compliance": True,
            "sms_notifications": True,
        },
        "stripe_product_id": "prod_test_growth",
        "stripe_monthly_price_id": "price_test_growth_monthly",
        "stripe_annual_price_id": "price_test_growth_annual",
    },
    {
        "code": "scale_test",
        "name": "Scale (Test Plan)",
        "description": "Development/test tier for multi-site UK SMB groups.",
        "monthly_price_gbp": Decimal("79.00"),
        "annual_price_gbp": Decimal("790.00"),
        "employee_limit": 250,
        "location_limit": 15,
        "feature_entitlements": {
            "workforce": True,
            "compliance": True,
            "sms_notifications": True,
        },
        "stripe_product_id": "prod_test_scale",
        "stripe_monthly_price_id": "price_test_scale_monthly",
        "stripe_annual_price_id": "price_test_scale_annual",
    },
]

ALLOWED_SUB_STATUSES = {
    "trialing",
    "active",
    "past_due",
    "cancelled",
    "canceled",
    "incomplete",
    "unpaid",
    "paused",
}


def _normalize_stripe_status(raw: str) -> str:
    val = (raw or "incomplete").lower()
    if val == "canceled":
        return "cancelled"
    return val if val in ALLOWED_SUB_STATUSES else "incomplete"


async def ensure_plans_seeded(db: AsyncSession) -> list[SubscriptionPlan]:
    """Idempotently seed configurable development/test subscription plans."""
    existing = {p.code: p for p in (await db.scalars(select(SubscriptionPlan))).all()}
    created = False
    for spec in TEST_PLANS:
        if spec["code"] not in existing:
            plan = SubscriptionPlan(**spec, currency="GBP", is_active=True, is_test_plan=True)
            db.add(plan)
            existing[spec["code"]] = plan
            created = True
    if created:
        await db.flush()
    return list(existing.values())


async def list_plans(db: AsyncSession) -> list[SubscriptionPlan]:
    await ensure_plans_seeded(db)
    return list(
        (
            await db.scalars(
                select(SubscriptionPlan)
                .where(SubscriptionPlan.is_active.is_(True))
                .order_by(SubscriptionPlan.monthly_price_gbp.asc())
            )
        ).all()
    )


async def get_or_create_subscription(
    db: AsyncSession, *, business_id: UUID
) -> tuple[BusinessSubscription, SubscriptionPlan]:
    row = (
        await db.execute(
            select(BusinessSubscription, SubscriptionPlan)
            .join(SubscriptionPlan, SubscriptionPlan.id == BusinessSubscription.plan_id)
            .where(BusinessSubscription.business_id == business_id)
        )
    ).first()
    if row is not None:
        return row[0], row[1]

    plans = await ensure_plans_seeded(db)
    starter = next((p for p in plans if p.code == "starter_test"), plans[0])
    now = datetime.now(UTC)
    sub = BusinessSubscription(
        business_id=business_id,
        plan_id=starter.id,
        status="trialing",
        billing_interval="monthly",
        current_period_start=now,
        current_period_end=now + timedelta(days=14),
    )
    db.add(sub)
    await db.flush()
    db.add(
        SubscriptionHistory(
            business_id=business_id,
            subscription_id=sub.id,
            action="trial_started",
            previous_status=None,
            new_status="trialing",
            previous_plan_code=None,
            new_plan_code=starter.code,
            source="system",
            notes="Initial 14-day test trial provisioned.",
        )
    )
    await db.flush()
    return sub, starter


def to_subscription_response(
    sub: BusinessSubscription, plan: SubscriptionPlan
) -> BusinessSubscriptionResponse:
    return BusinessSubscriptionResponse(
        id=sub.id,
        business_id=sub.business_id,
        plan_id=plan.id,
        plan_code=plan.code,
        plan_name=plan.name,
        status=sub.status,
        billing_interval=sub.billing_interval,
        current_period_start=sub.current_period_start,
        current_period_end=sub.current_period_end,
        cancel_at_period_end=sub.cancel_at_period_end,
        cancelled_at=sub.cancelled_at,
        employee_limit=plan.employee_limit,
        location_limit=plan.location_limit,
        feature_entitlements=plan.feature_entitlements or {},
        is_test_mode=not get_settings().stripe_secret_key,
    )


async def get_or_create_billing_customer(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    gateway: StripeGateway | None = None,
) -> BillingCustomer:
    existing = await db.scalar(
        select(BillingCustomer).where(BillingCustomer.business_id == tenant.business.id)
    )
    if existing is not None:
        return existing

    gw = gateway or StripeGateway()
    email = tenant.business.business_email or tenant.user.email
    stripe_cus_id = await gw.create_customer(
        business_id=str(tenant.business.id),
        business_name=tenant.business.name,
        email=email,
    )
    customer = BillingCustomer(
        business_id=tenant.business.id,
        stripe_customer_id=stripe_cus_id,
        billing_email=email,
    )
    db.add(customer)
    try:
        await db.flush()
    except IntegrityError:
        await db.rollback()
        existing = await db.scalar(
            select(BillingCustomer).where(BillingCustomer.business_id == tenant.business.id)
        )
        if existing is not None:
            return existing
        raise
    return customer


async def create_checkout_session(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    payload: CheckoutSessionRequest,
    ip_hash: str | None = None,
    gateway: StripeGateway | None = None,
) -> CheckoutSessionResponse:
    await ensure_plans_seeded(db)
    plan = await db.scalar(
        select(SubscriptionPlan).where(
            SubscriptionPlan.code == payload.plan_code,
            SubscriptionPlan.is_active.is_(True),
        )
    )
    if plan is None:
        raise NotFoundError("Selected subscription plan was not found or is inactive.")

    price_id = (
        plan.stripe_annual_price_id
        if payload.billing_interval == "annual"
        else plan.stripe_monthly_price_id
    )
    if not price_id:
        raise ValidationError("Selected plan does not have a configured Stripe price reference.")

    customer = await get_or_create_billing_customer(db, tenant=tenant, gateway=gateway)
    sub, _ = await get_or_create_subscription(db, business_id=tenant.business.id)
    if sub.billing_customer_id is None:
        sub.billing_customer_id = customer.id
        await db.flush()

    settings = get_settings()
    base = settings.app_base_url.rstrip("/")
    success_url = payload.success_url or f"{base}/billing/success"
    cancel_url = payload.cancel_url or f"{base}/billing/cancel"

    gw = gateway or StripeGateway()
    res = await gw.create_checkout_session(
        customer_id=customer.stripe_customer_id,
        price_id=price_id,
        business_id=str(tenant.business.id),
        plan_code=plan.code,
        billing_interval=payload.billing_interval,
        success_url=success_url,
        cancel_url=cancel_url,
    )
    await record_audit_event(
        db,
        action="billing.checkout_created",
        entity_type="business_subscription",
        entity_id=sub.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"plan_code": plan.code, "interval": payload.billing_interval, "mode": res.mode},
    )
    return CheckoutSessionResponse(
        checkout_session_id=res.session_id,
        checkout_url=res.url,
        stripe_customer_id=customer.stripe_customer_id,
        mode="stripe" if res.mode == "stripe" else "test_mock",
    )


async def create_portal_session(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    gateway: StripeGateway | None = None,
) -> BillingPortalResponse:
    customer = await get_or_create_billing_customer(db, tenant=tenant, gateway=gateway)
    base = get_settings().app_base_url.rstrip("/")
    gw = gateway or StripeGateway()
    url, mode = await gw.create_billing_portal_session(
        customer_id=customer.stripe_customer_id,
        return_url=f"{base}/billing",
    )
    return BillingPortalResponse(
        portal_url=url,
        mode="stripe" if mode == "stripe" else "test_mock",
    )


async def change_plan(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    payload: ChangePlanRequest,
    ip_hash: str | None = None,
) -> BusinessSubscriptionResponse:
    await ensure_plans_seeded(db)
    target_plan = await db.scalar(
        select(SubscriptionPlan).where(
            SubscriptionPlan.code == payload.plan_code,
            SubscriptionPlan.is_active.is_(True),
        )
    )
    if target_plan is None:
        raise NotFoundError("Target subscription plan not found.")

    sub, current_plan = await get_or_create_subscription(db, business_id=tenant.business.id)
    prev_plan_code = current_plan.code
    sub.plan_id = target_plan.id
    sub.billing_interval = payload.billing_interval
    await db.flush()

    db.add(
        SubscriptionHistory(
            business_id=tenant.business.id,
            subscription_id=sub.id,
            action="plan_changed",
            previous_status=sub.status,
            new_status=sub.status,
            previous_plan_code=prev_plan_code,
            new_plan_code=target_plan.code,
            source="api",
            notes=f"Changed plan to {target_plan.code} ({payload.billing_interval}).",
        )
    )
    await record_audit_event(
        db,
        action="billing.plan_changed",
        entity_type="business_subscription",
        entity_id=sub.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"from": prev_plan_code, "to": target_plan.code},
    )
    return to_subscription_response(sub, target_plan)


async def cancel_subscription(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    payload: CancelSubscriptionRequest,
    ip_hash: str | None = None,
) -> BusinessSubscriptionResponse:
    sub, plan = await get_or_create_subscription(db, business_id=tenant.business.id)
    if sub.status == "cancelled":
        raise ConflictError("Subscription is already cancelled.")
    prev_status = sub.status
    now = datetime.now(UTC)
    if payload.at_period_end:
        sub.cancel_at_period_end = True
    else:
        sub.status = "cancelled"
        sub.cancel_at_period_end = False
        sub.cancelled_at = now
    await db.flush()

    db.add(
        SubscriptionHistory(
            business_id=tenant.business.id,
            subscription_id=sub.id,
            action="cancellation_requested" if payload.at_period_end else "cancelled",
            previous_status=prev_status,
            new_status=sub.status,
            previous_plan_code=plan.code,
            new_plan_code=plan.code,
            source="api",
            notes=payload.reason or "Cancelled by business billing administrator.",
        )
    )
    await record_audit_event(
        db,
        action="billing.subscription_cancelled",
        entity_type="business_subscription",
        entity_id=sub.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"at_period_end": payload.at_period_end},
    )
    return to_subscription_response(sub, plan)


async def reactivate_subscription(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    ip_hash: str | None = None,
) -> BusinessSubscriptionResponse:
    sub, plan = await get_or_create_subscription(db, business_id=tenant.business.id)
    if sub.status == "cancelled" and not sub.cancel_at_period_end:
        raise ConflictError("Cancelled subscriptions require a new checkout session.")
    sub.cancel_at_period_end = False
    await db.flush()
    db.add(
        SubscriptionHistory(
            business_id=tenant.business.id,
            subscription_id=sub.id,
            action="reactivated",
            previous_status=sub.status,
            new_status=sub.status,
            previous_plan_code=plan.code,
            new_plan_code=plan.code,
            source="api",
            notes="Scheduled cancellation cleared.",
        )
    )
    await record_audit_event(
        db,
        action="billing.subscription_reactivated",
        entity_type="business_subscription",
        entity_id=sub.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
    )
    return to_subscription_response(sub, plan)


async def list_invoices(db: AsyncSession, *, business_id: UUID) -> list[BillingInvoice]:
    return list(
        (
            await db.scalars(
                select(BillingInvoice)
                .where(BillingInvoice.business_id == business_id)
                .order_by(BillingInvoice.created_at.desc())
            )
        ).all()
    )


async def list_history(db: AsyncSession, *, business_id: UUID) -> list[SubscriptionHistory]:
    return list(
        (
            await db.scalars(
                select(SubscriptionHistory)
                .where(SubscriptionHistory.business_id == business_id)
                .order_by(SubscriptionHistory.created_at.desc())
            )
        ).all()
    )


async def _set_pg_tenant_context(db: AsyncSession, business_id: UUID) -> None:
    bind = db.get_bind()
    if bind is not None and bind.dialect.name == "postgresql":
        await db.execute(
            text("SELECT set_config('app.current_business_id', :bid, true)"),
            {"bid": str(business_id)},
        )


async def process_stripe_webhook(
    db: AsyncSession,
    *,
    raw_body: bytes,
    signature_header: str | None,
) -> tuple[str, str]:
    """Verify Stripe signature, enforce idempotency, and synchronize subscription state."""
    settings = get_settings()
    verify_stripe_webhook_signature(
        raw_body=raw_body,
        signature_header=signature_header,
        webhook_secret=settings.stripe_webhook_secret,
        tolerance_seconds=settings.stripe_webhook_tolerance_seconds,
    )
    try:
        event = json.loads(raw_body.decode("utf-8"))
    except ValueError as exc:
        raise ValidationError("Invalid JSON payload in Stripe webhook.") from exc

    event_id = str(event.get("id") or "")
    event_type = str(event.get("type") or "")
    created_ts = int(event.get("created") or int(datetime.now(UTC).timestamp()))
    event_dt = datetime.fromtimestamp(created_ts, tz=UTC)
    if not event_id or not event_type:
        raise ValidationError("Stripe webhook missing id or type.")

    # Idempotency guard via unique stripe_event_id
    existing_evt = await db.scalar(
        select(BillingEvent).where(BillingEvent.stripe_event_id == event_id)
    )
    if existing_evt is not None and existing_evt.status in {"processed", "ignored"}:
        return event_id, "duplicate_ignored"

    obj: dict[str, Any] = (event.get("data") or {}).get("object") or {}
    customer_id = obj.get("customer")

    # Resolve business strictly via stored BillingCustomer or BusinessSubscription
    business_id: UUID | None = None
    if customer_id:
        cus = await db.scalar(
            select(BillingCustomer).where(BillingCustomer.stripe_customer_id == str(customer_id))
        )
        if cus is not None:
            business_id = cus.business_id

    if existing_evt is None:
        evt_row = BillingEvent(
            stripe_event_id=event_id,
            event_type=event_type,
            event_created_at=event_dt,
            business_id=business_id,
            status="received",
            payload_summary={"object_id": obj.get("id"), "customer": customer_id},
        )
        db.add(evt_row)
        try:
            await db.flush()
        except IntegrityError:
            await db.rollback()
            return event_id, "duplicate_ignored"
    else:
        evt_row = existing_evt

    if business_id is None:
        evt_row.status = "ignored"
        evt_row.processed_at = datetime.now(UTC)
        await db.flush()
        return event_id, "ignored_unknown_customer"

    await _set_pg_tenant_context(db, business_id)
    sub, plan = await get_or_create_subscription(db, business_id=business_id)

    # Out-of-order protection for subscription state updates
    last_evt = (
        sub.last_event_created_at.replace(tzinfo=UTC)
        if sub.last_event_created_at is not None and sub.last_event_created_at.tzinfo is None
        else sub.last_event_created_at
    )
    is_stale = last_evt is not None and event_dt < last_evt

    if event_type in {
        "checkout.session.completed",
        "customer.subscription.created",
        "customer.subscription.updated",
        "customer.subscription.deleted",
    }:
        if not is_stale:
            prev_status = sub.status
            if event_type == "checkout.session.completed":
                sub.status = "active"
                if obj.get("subscription"):
                    sub.stripe_subscription_id = str(obj["subscription"])
            elif event_type == "customer.subscription.deleted":
                sub.status = "cancelled"
                sub.cancelled_at = event_dt
            else:
                sub.status = _normalize_stripe_status(str(obj.get("status", "active")))
                if obj.get("id"):
                    sub.stripe_subscription_id = str(obj["id"])
                if obj.get("current_period_start"):
                    sub.current_period_start = datetime.fromtimestamp(
                        int(obj["current_period_start"]), tz=UTC
                    )
                if obj.get("current_period_end"):
                    sub.current_period_end = datetime.fromtimestamp(
                        int(obj["current_period_end"]), tz=UTC
                    )
                sub.cancel_at_period_end = bool(obj.get("cancel_at_period_end", False))

            sub.last_event_created_at = event_dt
            db.add(
                SubscriptionHistory(
                    business_id=business_id,
                    subscription_id=sub.id,
                    action=f"stripe.{event_type}",
                    previous_status=prev_status,
                    new_status=sub.status,
                    previous_plan_code=plan.code,
                    new_plan_code=plan.code,
                    source="stripe_webhook",
                )
            )

    elif event_type in {"invoice.paid", "invoice.payment_failed", "invoice.finalized"}:
        inv_id = str(obj.get("id") or "")
        if inv_id:
            inv = await db.scalar(
                select(BillingInvoice).where(BillingInvoice.stripe_invoice_id == inv_id)
            )
            inv_status = (
                "paid"
                if event_type == "invoice.paid"
                else ("payment_failed" if event_type == "invoice.payment_failed" else "open")
            )
            if inv is None:
                inv = BillingInvoice(
                    business_id=business_id,
                    subscription_id=sub.id,
                    stripe_invoice_id=inv_id,
                    invoice_number=obj.get("number"),
                    status=inv_status,
                    amount_due_pence=int(obj.get("amount_due") or 0),
                    amount_paid_pence=int(obj.get("amount_paid") or 0),
                    currency=str(obj.get("currency") or "gbp").upper()[:3],
                    hosted_invoice_url=obj.get("hosted_invoice_url"),
                    invoice_pdf_url=obj.get("invoice_pdf"),
                    paid_at=event_dt if event_type == "invoice.paid" else None,
                )
                db.add(inv)
            else:
                inv.status = inv_status
                inv.amount_paid_pence = int(obj.get("amount_paid") or inv.amount_paid_pence)
                if event_type == "invoice.paid":
                    inv.paid_at = event_dt
        if event_type == "invoice.payment_failed" and not is_stale:
            sub.status = "past_due"
            sub.last_event_created_at = event_dt

    evt_row.status = "processed"
    evt_row.processed_at = datetime.now(UTC)
    await db.flush()
    return event_id, "processed"
