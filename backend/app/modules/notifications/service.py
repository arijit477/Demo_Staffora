"""Notification service: in-app centre, preferences, transactional outbox, and retry dispatcher."""

import logging
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import func, select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import TenantContext
from app.core.config import get_settings
from app.core.exceptions import NotFoundError, PermissionDeniedError, ValidationError
from app.modules.audit.service import record_audit_event
from app.modules.notifications.models import (
    Notification,
    NotificationDelivery,
    NotificationOutbox,
    NotificationPreference,
    NotificationTemplate,
)
from app.modules.notifications.providers import (
    EmailProvider,
    ProviderPermanentError,
    ProviderTransientError,
    SmsProvider,
    get_email_provider,
    get_sms_provider,
    verify_twilio_signature,
)
from app.modules.notifications.schemas import (
    NotificationListResponse,
    NotificationPreferenceUpdate,
    NotificationResponse,
    NotificationTemplateUpdate,
)
from app.modules.notifications.templates import ensure_templates_seeded, render_template_safely

logger = logging.getLogger(__name__)

TWILIO_STATUS_MAP = {
    "queued": "queued",
    "sending": "processing",
    "sent": "sent",
    "delivered": "delivered",
    "undelivered": "undelivered",
    "failed": "failed",
    "canceled": "cancelled",
}


async def list_notifications(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    page: int = 1,
    page_size: int = 20,
    unread_only: bool = False,
) -> NotificationListResponse:
    base_filter = [
        Notification.business_id == tenant.business.id,
        Notification.recipient_user_id == tenant.user.id,
    ]
    if unread_only:
        base_filter.append(Notification.is_read.is_(False))

    total = await db.scalar(select(func.count(Notification.id)).where(*base_filter)) or 0
    unread = (
        await db.scalar(
            select(func.count(Notification.id)).where(
                Notification.business_id == tenant.business.id,
                Notification.recipient_user_id == tenant.user.id,
                Notification.is_read.is_(False),
            )
        )
        or 0
    )
    rows = (
        await db.scalars(
            select(Notification)
            .where(*base_filter)
            .order_by(Notification.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()
    return NotificationListResponse(
        items=[NotificationResponse.model_validate(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
        unread_count=unread,
    )


async def get_unread_count(db: AsyncSession, *, tenant: TenantContext) -> int:
    return (
        await db.scalar(
            select(func.count(Notification.id)).where(
                Notification.business_id == tenant.business.id,
                Notification.recipient_user_id == tenant.user.id,
                Notification.is_read.is_(False),
            )
        )
        or 0
    )


async def mark_notification_read(
    db: AsyncSession, *, tenant: TenantContext, notification_id: UUID
) -> NotificationResponse:
    notif = await db.scalar(
        select(Notification).where(
            Notification.id == notification_id,
            Notification.business_id == tenant.business.id,
            Notification.recipient_user_id == tenant.user.id,
        )
    )
    if notif is None:
        raise NotFoundError("Notification not found.")
    if not notif.is_read:
        notif.is_read = True
        notif.read_at = datetime.now(UTC)
        await db.flush()
    return NotificationResponse.model_validate(notif)


async def mark_all_read(db: AsyncSession, *, tenant: TenantContext) -> int:
    now = datetime.now(UTC)
    res = await db.execute(
        update(Notification)
        .where(
            Notification.business_id == tenant.business.id,
            Notification.recipient_user_id == tenant.user.id,
            Notification.is_read.is_(False),
        )
        .values(is_read=True, read_at=now)
    )
    await db.flush()
    return int(res.rowcount or 0)


async def get_or_create_preferences(
    db: AsyncSession, *, business_id: UUID, user_id: UUID
) -> NotificationPreference:
    pref = await db.scalar(
        select(NotificationPreference).where(
            NotificationPreference.business_id == business_id,
            NotificationPreference.user_id == user_id,
        )
    )
    if pref is None:
        pref = NotificationPreference(
            business_id=business_id,
            user_id=user_id,
            email_enabled=True,
            sms_enabled=False,
            in_app_enabled=True,
            sms_opted_out=False,
            phone_verified=False,
            category_preferences={
                "compliance": True,
                "workforce": True,
                "billing": True,
                "security": True,
            },
        )
        db.add(pref)
        await db.flush()
    return pref


async def update_preferences(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    payload: NotificationPreferenceUpdate,
    ip_hash: str | None = None,
) -> NotificationPreference:
    pref = await get_or_create_preferences(
        db, business_id=tenant.business.id, user_id=tenant.user.id
    )
    if payload.sms_opted_out is True and not pref.sms_opted_out:
        pref.sms_opted_out = True
        pref.sms_opted_out_at = datetime.now(UTC)
        pref.sms_enabled = False
    elif payload.sms_enabled is True and pref.sms_opted_out:
        raise ValidationError("SMS cannot be re-enabled automatically after an opt-out.")

    if payload.email_enabled is not None:
        pref.email_enabled = payload.email_enabled
    if payload.sms_enabled is not None and not pref.sms_opted_out:
        pref.sms_enabled = payload.sms_enabled
    if payload.in_app_enabled is not None:
        pref.in_app_enabled = payload.in_app_enabled
    if payload.category_preferences is not None:
        pref.category_preferences = payload.category_preferences
    if payload.quiet_hours_start is not None:
        pref.quiet_hours_start = payload.quiet_hours_start
    if payload.quiet_hours_end is not None:
        pref.quiet_hours_end = payload.quiet_hours_end

    await db.flush()
    await record_audit_event(
        db,
        action="notification.preferences_updated",
        entity_type="notification_preference",
        entity_id=pref.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={
            "email_enabled": pref.email_enabled,
            "sms_enabled": pref.sms_enabled,
            "sms_opted_out": pref.sms_opted_out,
        },
    )
    return pref


async def list_templates(db: AsyncSession) -> list[NotificationTemplate]:
    await ensure_templates_seeded(db)
    return list(
        (await db.scalars(select(NotificationTemplate).order_by(NotificationTemplate.code))).all()
    )


async def update_template(
    db: AsyncSession, *, template_id: UUID, payload: NotificationTemplateUpdate
) -> NotificationTemplate:
    tpl = await db.scalar(
        select(NotificationTemplate).where(NotificationTemplate.id == template_id)
    )
    if tpl is None:
        raise NotFoundError("Notification template not found.")
    if payload.subject_template is not None:
        tpl.subject_template = payload.subject_template
    if payload.html_template is not None:
        tpl.html_template = payload.html_template
    if payload.text_template is not None:
        tpl.text_template = payload.text_template
    if payload.is_active is not None:
        tpl.is_active = payload.is_active
    tpl.version += 1
    await db.flush()
    return tpl


async def list_deliveries(
    db: AsyncSession, *, business_id: UUID, limit: int = 50
) -> list[NotificationDelivery]:
    return list(
        (
            await db.scalars(
                select(NotificationDelivery)
                .where(NotificationDelivery.business_id == business_id)
                .order_by(NotificationDelivery.created_at.desc())
                .limit(limit)
            )
        ).all()
    )


async def publish_notification_event(
    db: AsyncSession,
    *,
    business_id: UUID,
    recipient_user_id: UUID,
    event_type: str,
    category: str,
    title: str,
    message: str,
    idempotency_key: str,
    template_code: str | None = None,
    recipient_email: str | None = None,
    recipient_phone: str | None = None,
    related_entity_type: str | None = None,
    related_entity_id: UUID | None = None,
    template_vars: dict[str, Any] | None = None,
    is_essential: bool = False,
) -> None:
    """Publish a domain notification event into in-app + transactional outbox respecting prefs."""
    pref = await get_or_create_preferences(db, business_id=business_id, user_id=recipient_user_id)
    cat_enabled = bool((pref.category_preferences or {}).get(category, True))
    if not is_essential and not cat_enabled:
        return

    if pref.in_app_enabled or is_essential:
        db.add(
            Notification(
                business_id=business_id,
                recipient_user_id=recipient_user_id,
                notification_type=event_type,
                category=category,
                title=title[:160],
                message=message[:500],
                related_entity_type=related_entity_type,
                related_entity_id=related_entity_id,
            )
        )

    now = datetime.now(UTC)
    vars_dict = dict(template_vars or {})
    if template_code and recipient_email and (pref.email_enabled or is_essential):
        outbox_email = NotificationOutbox(
            business_id=business_id,
            idempotency_key=f"{idempotency_key}:email",
            event_type=event_type,
            channel="email",
            recipient_user_id=recipient_user_id,
            recipient_address=recipient_email,
            template_code=template_code,
            payload_json=vars_dict,
            status="pending",
            next_attempt_at=now,
        )
        try:
            async with db.begin_nested():
                db.add(outbox_email)
                await db.flush()
        except IntegrityError:
            pass

    if (
        template_code
        and recipient_phone
        and pref.sms_enabled
        and not pref.sms_opted_out
        and pref.phone_verified
    ):
        sms_tpl = f"{template_code}_sms"
        outbox_sms = NotificationOutbox(
            business_id=business_id,
            idempotency_key=f"{idempotency_key}:sms",
            event_type=event_type,
            channel="sms",
            recipient_user_id=recipient_user_id,
            recipient_address=recipient_phone,
            template_code=sms_tpl,
            payload_json=vars_dict,
            status="pending",
            next_attempt_at=now,
        )
        try:
            async with db.begin_nested():
                db.add(outbox_sms)
                await db.flush()
        except IntegrityError:
            pass


async def process_outbox_batch(
    db: AsyncSession,
    *,
    email_provider: EmailProvider | None = None,
    sms_provider: SmsProvider | None = None,
    limit: int = 25,
) -> int:
    """Dispatch due outbox items with exponential backoff and dead-letter handling."""
    await ensure_templates_seeded(db)
    now = datetime.now(UTC)
    due = (
        await db.scalars(
            select(NotificationOutbox)
            .where(
                NotificationOutbox.status.in_(["pending", "failed"]),
                NotificationOutbox.next_attempt_at <= now,
            )
            .order_by(NotificationOutbox.next_attempt_at.asc())
            .limit(limit)
        )
    ).all()

    email_gw = email_provider or get_email_provider()
    sms_gw = sms_provider or get_sms_provider()
    processed = 0

    for item in due:
        item.status = "processing"
        item.attempt_count += 1
        processed += 1

        tpl = await db.scalar(
            select(NotificationTemplate).where(
                NotificationTemplate.code == item.template_code,
                NotificationTemplate.is_active.is_(True),
            )
        )
        if tpl is None:
            item.status = "permanently_failed"
            item.last_error = f"Template '{item.template_code}' missing or inactive."
            continue

        subject, html_body, text_body = render_template_safely(tpl, item.payload_json or {})
        try:
            if item.channel == "email":
                if not item.recipient_address:
                    raise ProviderPermanentError("Missing recipient email address.")
                res = await email_gw.send_email(
                    to_address=item.recipient_address,
                    subject=subject,
                    html_body=html_body,
                    text_body=text_body,
                )
            elif item.channel == "sms":
                if not item.recipient_address:
                    raise ProviderPermanentError("Missing recipient phone number.")
                res = await sms_gw.send_sms(
                    to_number=item.recipient_address,
                    body=text_body,
                )
            else:
                raise ProviderPermanentError(f"Unsupported channel '{item.channel}'.")

            item.status = "sent"
            item.last_error = None
            db.add(
                NotificationDelivery(
                    business_id=item.business_id,
                    outbox_id=item.id,
                    recipient_user_id=item.recipient_user_id,
                    recipient_address=item.recipient_address,
                    notification_type=item.event_type,
                    template_code=item.template_code,
                    channel=item.channel,
                    provider=res.provider,
                    provider_message_id=res.message_id,
                    status=res.status,
                    attempt_count=item.attempt_count,
                    sent_at=now,
                )
            )
        except ProviderTransientError as exc:
            item.last_error = str(exc)[:500]
            if item.attempt_count >= item.max_attempts:
                item.status = "permanently_failed"
            else:
                item.status = "failed"
                backoff = 60 * (2 ** (item.attempt_count - 1))
                item.next_attempt_at = now + timedelta(seconds=backoff)
            db.add(
                NotificationDelivery(
                    business_id=item.business_id,
                    outbox_id=item.id,
                    recipient_user_id=item.recipient_user_id,
                    recipient_address=item.recipient_address,
                    notification_type=item.event_type,
                    template_code=item.template_code,
                    channel=item.channel,
                    provider="ses" if item.channel == "email" else "twilio",
                    status="failed",
                    attempt_count=item.attempt_count,
                    failure_detail=item.last_error,
                )
            )
        except ProviderPermanentError as exc:
            item.status = "permanently_failed"
            item.last_error = str(exc)[:500]
            db.add(
                NotificationDelivery(
                    business_id=item.business_id,
                    outbox_id=item.id,
                    recipient_user_id=item.recipient_user_id,
                    recipient_address=item.recipient_address,
                    notification_type=item.event_type,
                    template_code=item.template_code,
                    channel=item.channel,
                    provider="ses" if item.channel == "email" else "twilio",
                    status="failed",
                    attempt_count=item.attempt_count,
                    failure_detail=item.last_error,
                )
            )

    await db.flush()
    return processed


async def process_twilio_status_callback(
    db: AsyncSession,
    *,
    url: str,
    params: dict[str, str],
    signature: str | None,
) -> str:
    """Validate X-Twilio-Signature and idempotently update SMS delivery status."""
    settings = get_settings()
    if not verify_twilio_signature(
        url=url,
        params=params,
        signature=signature,
        auth_token=settings.twilio_auth_token,
    ):
        raise PermissionDeniedError("Invalid Twilio callback signature.")

    message_sid = params.get("MessageSid") or ""
    raw_status = (params.get("MessageStatus") or "").lower()
    mapped = TWILIO_STATUS_MAP.get(raw_status)
    if not message_sid or not mapped:
        raise ValidationError("Twilio callback missing MessageSid or valid MessageStatus.")

    bind = db.get_bind()
    if bind is not None and bind.dialect.name == "postgresql":
        # Look up delivery's business_id via trusted server query
        bid = await db.scalar(
            text(
                "SELECT business_id FROM notification_deliveries "
                "WHERE provider_message_id = :sid LIMIT 1"
            ),
            {"sid": message_sid},
        )
        if bid is not None:
            await db.execute(
                text("SELECT set_config('app.current_business_id', :bid, true)"),
                {"bid": str(bid)},
            )

    delivery = await db.scalar(
        select(NotificationDelivery).where(NotificationDelivery.provider_message_id == message_sid)
    )
    if delivery is None:
        return "ignored"
    if delivery.status == mapped:
        return "duplicate_ignored"

    delivery.status = mapped
    if mapped == "delivered":
        delivery.delivered_at = datetime.now(UTC)
    if mapped in {"failed", "undelivered"}:
        err_code = params.get("ErrorCode") or ""
        delivery.failure_detail = f"Twilio status={mapped} code={err_code}".strip()
    await db.flush()
    return "updated"
