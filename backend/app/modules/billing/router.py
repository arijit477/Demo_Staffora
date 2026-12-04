"""FastAPI router for SaaS billing, subscriptions, plans, and Stripe webhooks."""

from fastapi import APIRouter, Depends, Header, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import TenantContext, require_permission
from app.core.security import hash_ip
from app.database.session import get_db
from app.modules.billing import service
from app.modules.billing.schemas import (
    BillingInvoiceResponse,
    BillingPortalResponse,
    BusinessSubscriptionResponse,
    CancelSubscriptionRequest,
    ChangePlanRequest,
    CheckoutSessionRequest,
    CheckoutSessionResponse,
    SubscriptionHistoryResponse,
    SubscriptionPlanResponse,
    WebhookAckResponse,
)

router = APIRouter(tags=["billing"])


@router.get("/billing/plans", response_model=list[SubscriptionPlanResponse])
async def list_subscription_plans(
    _tenant: TenantContext = Depends(require_permission("billing.read")),
    db: AsyncSession = Depends(get_db),
) -> list[SubscriptionPlanResponse]:
    plans = await service.list_plans(db)
    return [SubscriptionPlanResponse.model_validate(p) for p in plans]


@router.get("/billing/subscription", response_model=BusinessSubscriptionResponse)
async def get_current_subscription(
    tenant: TenantContext = Depends(require_permission("billing.read")),
    db: AsyncSession = Depends(get_db),
) -> BusinessSubscriptionResponse:
    sub, plan = await service.get_or_create_subscription(db, business_id=tenant.business.id)
    return service.to_subscription_response(sub, plan)


@router.post(
    "/billing/checkout",
    response_model=CheckoutSessionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def start_checkout(
    payload: CheckoutSessionRequest,
    request: Request,
    tenant: TenantContext = Depends(require_permission("billing.manage")),
    db: AsyncSession = Depends(get_db),
) -> CheckoutSessionResponse:
    ip_hash = hash_ip(request.client.host if request.client else None)
    return await service.create_checkout_session(
        db, tenant=tenant, payload=payload, ip_hash=ip_hash
    )


@router.post("/billing/portal", response_model=BillingPortalResponse)
async def open_billing_portal(
    tenant: TenantContext = Depends(require_permission("billing.manage")),
    db: AsyncSession = Depends(get_db),
) -> BillingPortalResponse:
    return await service.create_portal_session(db, tenant=tenant)


@router.post("/billing/subscription/change", response_model=BusinessSubscriptionResponse)
async def change_subscription_plan(
    payload: ChangePlanRequest,
    request: Request,
    tenant: TenantContext = Depends(require_permission("billing.manage")),
    db: AsyncSession = Depends(get_db),
) -> BusinessSubscriptionResponse:
    ip_hash = hash_ip(request.client.host if request.client else None)
    return await service.change_plan(db, tenant=tenant, payload=payload, ip_hash=ip_hash)


@router.post("/billing/subscription/cancel", response_model=BusinessSubscriptionResponse)
async def cancel_subscription(
    payload: CancelSubscriptionRequest,
    request: Request,
    tenant: TenantContext = Depends(require_permission("billing.manage")),
    db: AsyncSession = Depends(get_db),
) -> BusinessSubscriptionResponse:
    ip_hash = hash_ip(request.client.host if request.client else None)
    return await service.cancel_subscription(db, tenant=tenant, payload=payload, ip_hash=ip_hash)


@router.post("/billing/subscription/reactivate", response_model=BusinessSubscriptionResponse)
async def reactivate_subscription(
    request: Request,
    tenant: TenantContext = Depends(require_permission("billing.manage")),
    db: AsyncSession = Depends(get_db),
) -> BusinessSubscriptionResponse:
    ip_hash = hash_ip(request.client.host if request.client else None)
    return await service.reactivate_subscription(db, tenant=tenant, ip_hash=ip_hash)


@router.get("/billing/invoices", response_model=list[BillingInvoiceResponse])
async def list_billing_invoices(
    tenant: TenantContext = Depends(require_permission("billing.read")),
    db: AsyncSession = Depends(get_db),
) -> list[BillingInvoiceResponse]:
    rows = await service.list_invoices(db, business_id=tenant.business.id)
    return [BillingInvoiceResponse.model_validate(r) for r in rows]


@router.get("/billing/history", response_model=list[SubscriptionHistoryResponse])
async def list_subscription_history(
    tenant: TenantContext = Depends(require_permission("billing.read")),
    db: AsyncSession = Depends(get_db),
) -> list[SubscriptionHistoryResponse]:
    rows = await service.list_history(db, business_id=tenant.business.id)
    return [SubscriptionHistoryResponse.model_validate(r) for r in rows]


@router.post("/webhooks/stripe", response_model=WebhookAckResponse)
async def stripe_webhook(
    request: Request,
    stripe_signature: str | None = Header(default=None, alias="Stripe-Signature"),
    db: AsyncSession = Depends(get_db),
) -> WebhookAckResponse:
    """Signature-verified, idempotent Stripe webhook endpoint (no user JWT required)."""
    raw_body = await request.body()
    event_id, status_str = await service.process_stripe_webhook(
        db, raw_body=raw_body, signature_header=stripe_signature
    )
    return WebhookAckResponse(received=True, event_id=event_id, status=status_str)
