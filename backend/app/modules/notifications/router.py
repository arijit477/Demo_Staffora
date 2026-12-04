"""FastAPI router for notifications, preferences, templates, deliveries, and Twilio callbacks."""

from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import TenantContext, require_permission
from app.core.security import hash_ip
from app.database.session import get_db
from app.modules.notifications import service
from app.modules.notifications.schemas import (
    NotificationDeliveryResponse,
    NotificationListResponse,
    NotificationPreferenceResponse,
    NotificationPreferenceUpdate,
    NotificationResponse,
    NotificationTemplateResponse,
    NotificationTemplateUpdate,
    UnreadCountResponse,
)

router = APIRouter(tags=["notifications"])


@router.get("/notifications", response_model=NotificationListResponse)
async def list_my_notifications(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    unread_only: bool = Query(default=False),
    tenant: TenantContext = Depends(require_permission("notification.read")),
    db: AsyncSession = Depends(get_db),
) -> NotificationListResponse:
    return await service.list_notifications(
        db, tenant=tenant, page=page, page_size=page_size, unread_only=unread_only
    )


@router.get("/notifications/unread-count", response_model=UnreadCountResponse)
async def get_unread_count(
    tenant: TenantContext = Depends(require_permission("notification.read")),
    db: AsyncSession = Depends(get_db),
) -> UnreadCountResponse:
    cnt = await service.get_unread_count(db, tenant=tenant)
    return UnreadCountResponse(unread_count=cnt)


@router.post("/notifications/{notification_id}/read", response_model=NotificationResponse)
async def mark_read(
    notification_id: UUID,
    tenant: TenantContext = Depends(require_permission("notification.read")),
    db: AsyncSession = Depends(get_db),
) -> NotificationResponse:
    return await service.mark_notification_read(db, tenant=tenant, notification_id=notification_id)


@router.post("/notifications/read-all")
async def mark_all_read(
    tenant: TenantContext = Depends(require_permission("notification.read")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, int]:
    updated = await service.mark_all_read(db, tenant=tenant)
    return {"updated": updated}


@router.get("/notifications/preferences", response_model=NotificationPreferenceResponse)
async def get_preferences(
    tenant: TenantContext = Depends(require_permission("notification.read")),
    db: AsyncSession = Depends(get_db),
) -> NotificationPreferenceResponse:
    pref = await service.get_or_create_preferences(
        db, business_id=tenant.business.id, user_id=tenant.user.id
    )
    return NotificationPreferenceResponse.model_validate(pref)


@router.patch("/notifications/preferences", response_model=NotificationPreferenceResponse)
async def update_preferences(
    payload: NotificationPreferenceUpdate,
    request: Request,
    tenant: TenantContext = Depends(require_permission("notification.preferences.update")),
    db: AsyncSession = Depends(get_db),
) -> NotificationPreferenceResponse:
    ip_hash = hash_ip(request.client.host if request.client else None)
    pref = await service.update_preferences(db, tenant=tenant, payload=payload, ip_hash=ip_hash)
    return NotificationPreferenceResponse.model_validate(pref)


@router.get("/notification-deliveries", response_model=list[NotificationDeliveryResponse])
async def list_deliveries(
    tenant: TenantContext = Depends(require_permission("notification.manage")),
    db: AsyncSession = Depends(get_db),
) -> list[NotificationDeliveryResponse]:
    rows = await service.list_deliveries(db, business_id=tenant.business.id)
    return [NotificationDeliveryResponse.model_validate(r) for r in rows]


@router.get("/notification-templates", response_model=list[NotificationTemplateResponse])
async def list_templates(
    _tenant: TenantContext = Depends(require_permission("notification.manage")),
    db: AsyncSession = Depends(get_db),
) -> list[NotificationTemplateResponse]:
    rows = await service.list_templates(db)
    return [NotificationTemplateResponse.model_validate(r) for r in rows]


@router.patch("/notification-templates/{template_id}", response_model=NotificationTemplateResponse)
async def update_template(
    template_id: UUID,
    payload: NotificationTemplateUpdate,
    _tenant: TenantContext = Depends(require_permission("notification.manage")),
    db: AsyncSession = Depends(get_db),
) -> NotificationTemplateResponse:
    tpl = await service.update_template(db, template_id=template_id, payload=payload)
    return NotificationTemplateResponse.model_validate(tpl)


@router.post("/callbacks/twilio/status")
async def twilio_status_callback(
    request: Request,
    x_twilio_signature: str | None = Header(default=None, alias="X-Twilio-Signature"),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Authenticated Twilio delivery status callback (X-Twilio-Signature verified)."""
    form = await request.form()
    params = {str(k): str(v) for k, v in form.items()}
    result = await service.process_twilio_status_callback(
        db,
        url=str(request.url),
        params=params,
        signature=x_twilio_signature,
    )
    return {"status": result}
