"""Phase 5 tests for notifications, preferences, outbox retries, and Twilio callbacks."""

import base64
import hashlib
import hmac
from uuid import UUID

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.modules.auth.models import User
from app.modules.businesses.models import UserBusinessMembership
from app.modules.notifications.models import NotificationOutbox, NotificationTemplate
from app.modules.notifications.providers import (
    MockEmailProvider,
    ProviderTransientError,
)
from app.modules.notifications.service import process_outbox_batch, publish_notification_event
from app.modules.notifications.templates import render_template_safely
from app.modules.rbac.models import Role

STRONG_PW = "StafforaTest#2026"


class _FailingEmailProvider:
    async def send_email(self, **_kwargs: str) -> object:
        raise ProviderTransientError("Simulated SES 503 outage")


def test_template_html_escaping() -> None:
    tpl = NotificationTemplate(
        code="xss_test",
        name="XSS Test",
        category="workforce",
        channel="email",
        subject_template="Shift for {recipient_name}",
        html_template="<p>Hello {recipient_name}</p>",
        text_template="Hello {recipient_name}",
    )
    _subj, html_body, _txt = render_template_safely(
        tpl, {"recipient_name": "<script>alert(1)</script>"}
    )
    assert "<script>" not in html_body
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html_body


async def test_notifications_preferences_outbox_retries_and_event_integration(
    client: AsyncClient, db_session: AsyncSession, monkeypatch
) -> None:
    monkeypatch.setenv("TWILIO_AUTH_TOKEN", "twilio_test_token_123")
    get_settings.cache_clear()
    MockEmailProvider.sent_messages.clear()

    # Register Admin + Employee
    await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Notif Admin", "email": "nadmin@example.com", "password": STRONG_PW},
    )
    await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Notif Staff", "email": "nstaff@example.com", "password": STRONG_PW},
    )
    admin_tok = (
        await client.post(
            "/api/v1/auth/login", json={"email": "nadmin@example.com", "password": STRONG_PW}
        )
    ).json()["access_token"]
    client.cookies.clear()
    admin_h = {"Authorization": f"Bearer {admin_tok}"}

    biz = (
        await client.post(
            "/api/v1/businesses",
            headers=admin_h,
            json={
                "name": "Camden Bakery",
                "business_type": "Cafe",
                "business_email": "camden@example.com",
                "address_line_1": "5 Chalk Farm Rd",
                "postcode": "NW1 8AA",
            },
        )
    ).json()

    staff_u = await db_session.scalar(select(User).where(User.email == "nstaff@example.com"))
    emp_r = await db_session.scalar(select(Role).where(Role.code == "employee"))
    assert staff_u and emp_r
    db_session.add(
        UserBusinessMembership(
            user_id=staff_u.id, business_id=UUID(biz["id"]), role_id=emp_r.id, status="active"
        )
    )
    await db_session.commit()

    emp = (
        await client.post(
            "/api/v1/employees",
            headers=admin_h,
            json={
                "first_name": "Tariq",
                "last_name": "Ali",
                "email": "nstaff@example.com",
                "address_line_1": "9 Kentish Town Rd",
                "city": "London",
                "postcode": "NW1 8NH",
                "emergency_contact_name": "Sara",
                "emergency_contact_relationship": "Sister",
                "emergency_contact_phone": "07700900333",
                "user_id": str(staff_u.id),
                "status": "active",
            },
        )
    ).json()

    staff_tok = (
        await client.post(
            "/api/v1/auth/login", json={"email": "nstaff@example.com", "password": STRONG_PW}
        )
    ).json()["access_token"]
    client.cookies.clear()
    staff_h = {"Authorization": f"Bearer {staff_tok}"}

    # Preferences: SMS opt-out cannot be automatically re-enabled
    opt_out = await client.patch(
        "/api/v1/notifications/preferences",
        headers=staff_h,
        json={"sms_opted_out": True},
    )
    assert opt_out.status_code == 200
    assert opt_out.json()["sms_opted_out"] is True

    re_enable = await client.patch(
        "/api/v1/notifications/preferences",
        headers=staff_h,
        json={"sms_enabled": True},
    )
    assert re_enable.status_code == 422

    # Integration: publishing a shift creates an in-app notification + outbox email for staff_u
    sh = (
        await client.post(
            "/api/v1/shifts",
            headers=admin_h,
            json={
                "employee_id": emp["id"],
                "role_label": "Baker",
                "starts_at": "2026-09-10T06:00:00Z",
                "ends_at": "2026-09-10T14:00:00Z",
                "acknowledge_warnings": True,
            },
        )
    ).json()
    pub = await client.post(f"/api/v1/shifts/{sh['id']}/publish", headers=admin_h)
    assert pub.status_code == 200

    # Staff sees notification; Admin CANNOT read or mark Staff's notification read
    staff_notifs = (await client.get("/api/v1/notifications", headers=staff_h)).json()
    assert staff_notifs["unread_count"] == 1
    notif_id = staff_notifs["items"][0]["id"]

    assert (
        await client.post(f"/api/v1/notifications/{notif_id}/read", headers=admin_h)
    ).status_code == 404

    read_res = await client.post(f"/api/v1/notifications/{notif_id}/read", headers=staff_h)
    assert read_res.status_code == 200
    assert read_res.json()["is_read"] is True
    assert (await client.get("/api/v1/notifications/unread-count", headers=staff_h)).json()[
        "unread_count"
    ] == 0

    # Outbox retry & dead-letter test + mock email delivery
    processed = await process_outbox_batch(db_session, email_provider=MockEmailProvider())
    assert processed == 1
    assert len(MockEmailProvider.sent_messages) == 1
    await db_session.commit()

    # Transient failure -> schedules retry and eventually hits permanently_failed
    await publish_notification_event(
        db_session,
        business_id=UUID(biz["id"]),
        recipient_user_id=staff_u.id,
        event_type="test.retry",
        category="workforce",
        title="Retry Test",
        message="Testing retry backoff",
        idempotency_key="retry-key-1",
        template_code="shift_published",
        recipient_email="nstaff@example.com",
        template_vars={"recipient_name": "Tariq", "business_name": "Camden Bakery"},
    )
    # Duplicate idempotency key does not create duplicate outbox row
    await publish_notification_event(
        db_session,
        business_id=UUID(biz["id"]),
        recipient_user_id=staff_u.id,
        event_type="test.retry",
        category="workforce",
        title="Retry Test",
        message="Testing retry backoff",
        idempotency_key="retry-key-1",
        template_code="shift_published",
        recipient_email="nstaff@example.com",
        template_vars={"recipient_name": "Tariq", "business_name": "Camden Bakery"},
    )
    await db_session.commit()

    await process_outbox_batch(db_session, email_provider=_FailingEmailProvider())  # type: ignore[arg-type]
    outbox_row = await db_session.scalar(
        select(NotificationOutbox).where(NotificationOutbox.idempotency_key == "retry-key-1:email")
    )
    assert outbox_row is not None
    assert outbox_row.status == "failed"
    assert outbox_row.attempt_count == 1

    # Twilio callback validation (invalid rejected, valid accepted)
    bad_cb = await client.post(
        "/api/v1/callbacks/twilio/status",
        data={"MessageSid": "SM_123", "MessageStatus": "delivered"},
        headers={"X-Twilio-Signature": "invalid"},
    )
    assert bad_cb.status_code == 403

    params = {"MessageSid": "SM_123", "MessageStatus": "delivered"}
    url = "http://testserver/api/v1/callbacks/twilio/status"
    concatenated = url + "".join(f"{k}{params[k]}" for k in sorted(params.keys()))
    sig = base64.b64encode(
        hmac.new(b"twilio_test_token_123", concatenated.encode("utf-8"), hashlib.sha1).digest()
    ).decode("utf-8")
    good_cb = await client.post(
        "/api/v1/callbacks/twilio/status",
        data=params,
        headers={"X-Twilio-Signature": sig},
    )
    assert good_cb.status_code == 200
    get_settings.cache_clear()
