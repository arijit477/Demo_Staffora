"""Phase 5 tests for Stripe billing, webhooks, idempotency, and entitlements."""

import hashlib
import hmac
import json
import time
from uuid import UUID

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.modules.auth.models import User
from app.modules.businesses.models import UserBusinessMembership
from app.modules.rbac.models import Role

STRONG_PW = "StafforaTest#2026"


def _sign_stripe_payload(payload_bytes: bytes, secret: str, ts: int | None = None) -> str:
    timestamp = ts or int(time.time())
    signed = f"{timestamp}.".encode() + payload_bytes
    sig = hmac.new(secret.encode("utf-8"), signed, hashlib.sha256).hexdigest()
    return f"t={timestamp},v1={sig}"


async def test_billing_checkout_webhooks_idempotency_and_entitlements(
    client: AsyncClient, db_session: AsyncSession, monkeypatch
) -> None:
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", "whsec_test_staffora_secret")
    get_settings.cache_clear()

    # Register Business Admin + Employee
    await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Bill Admin", "email": "billadmin@example.com", "password": STRONG_PW},
    )
    await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Bill Staff", "email": "billstaff@example.com", "password": STRONG_PW},
    )
    admin_tok = (
        await client.post(
            "/api/v1/auth/login", json={"email": "billadmin@example.com", "password": STRONG_PW}
        )
    ).json()["access_token"]
    client.cookies.clear()
    admin_h = {"Authorization": f"Bearer {admin_tok}"}

    biz = (
        await client.post(
            "/api/v1/businesses",
            headers=admin_h,
            json={
                "name": "Soho Bistro",
                "business_type": "Restaurant",
                "business_email": "soho@example.com",
                "address_line_1": "22 Greek St",
                "postcode": "W1D 4DU",
            },
        )
    ).json()

    staff_u = await db_session.scalar(select(User).where(User.email == "billstaff@example.com"))
    emp_r = await db_session.scalar(select(Role).where(Role.code == "employee"))
    assert staff_u and emp_r
    db_session.add(
        UserBusinessMembership(
            user_id=staff_u.id,
            business_id=UUID(biz["id"]),
            role_id=emp_r.id,
            status="active",
        )
    )
    await db_session.commit()

    staff_tok = (
        await client.post(
            "/api/v1/auth/login", json={"email": "billstaff@example.com", "password": STRONG_PW}
        )
    ).json()["access_token"]
    client.cookies.clear()
    staff_h = {"Authorization": f"Bearer {staff_tok}"}

    # Employee cannot access billing
    assert (await client.get("/api/v1/billing/plans", headers=staff_h)).status_code == 403
    assert (
        await client.post(
            "/api/v1/billing/checkout",
            headers=staff_h,
            json={"plan_code": "growth_test", "billing_interval": "monthly"},
        )
    ).status_code == 403

    # Admin lists plans and starts checkout twice -> reuses same Stripe customer ID
    plans = (await client.get("/api/v1/billing/plans", headers=admin_h)).json()
    assert len(plans) >= 3

    co1 = await client.post(
        "/api/v1/billing/checkout",
        headers=admin_h,
        json={"plan_code": "growth_test", "billing_interval": "monthly"},
    )
    assert co1.status_code == 201
    cus_id = co1.json()["stripe_customer_id"]
    assert co1.json()["mode"] == "test_mock"

    co2 = await client.post(
        "/api/v1/billing/checkout",
        headers=admin_h,
        json={"plan_code": "scale_test", "billing_interval": "annual"},
    )
    assert co2.status_code == 201
    assert co2.json()["stripe_customer_id"] == cus_id

    # Invalid webhook signature rejected
    bad_wh = await client.post(
        "/api/v1/webhooks/stripe",
        content=b'{"id":"evt_bad","type":"invoice.paid"}',
        headers={"Stripe-Signature": "t=123,v1=deadbeef"},
    )
    assert bad_wh.status_code == 422

    # Valid checkout.session.completed activates subscription
    now_ts = int(time.time())
    evt1 = json.dumps(
        {
            "id": "evt_checkout_1",
            "type": "checkout.session.completed",
            "created": now_ts,
            "data": {"object": {"id": "cs_1", "customer": cus_id, "subscription": "sub_123"}},
        }
    ).encode("utf-8")
    wh1 = await client.post(
        "/api/v1/webhooks/stripe",
        content=evt1,
        headers={"Stripe-Signature": _sign_stripe_payload(evt1, "whsec_test_staffora_secret")},
    )
    assert wh1.status_code == 200
    assert wh1.json()["status"] == "processed"

    # Duplicate webhook delivery is idempotent
    wh1_dup = await client.post(
        "/api/v1/webhooks/stripe",
        content=evt1,
        headers={"Stripe-Signature": _sign_stripe_payload(evt1, "whsec_test_staffora_secret")},
    )
    assert wh1_dup.status_code == 200
    assert wh1_dup.json()["status"] == "duplicate_ignored"

    sub = (await client.get("/api/v1/billing/subscription", headers=admin_h)).json()
    assert sub["status"] == "active"

    # Out-of-order older event does NOT overwrite newer active status with past_due
    stale_evt = json.dumps(
        {
            "id": "evt_stale_1",
            "type": "customer.subscription.updated",
            "created": now_ts - 600,
            "data": {"object": {"id": "sub_123", "customer": cus_id, "status": "past_due"}},
        }
    ).encode("utf-8")
    wh_stale = await client.post(
        "/api/v1/webhooks/stripe",
        content=stale_evt,
        headers={"Stripe-Signature": _sign_stripe_payload(stale_evt, "whsec_test_staffora_secret")},
    )
    assert wh_stale.status_code == 200
    assert (await client.get("/api/v1/billing/subscription", headers=admin_h)).json()[
        "status"
    ] == "active"

    # Invoice paid webhook populates invoice history
    inv_evt = json.dumps(
        {
            "id": "evt_inv_1",
            "type": "invoice.paid",
            "created": now_ts + 10,
            "data": {
                "object": {
                    "id": "in_test_1",
                    "number": "INV-0001",
                    "customer": cus_id,
                    "amount_due": 2900,
                    "amount_paid": 2900,
                    "currency": "gbp",
                }
            },
        }
    ).encode("utf-8")
    assert (
        await client.post(
            "/api/v1/webhooks/stripe",
            content=inv_evt,
            headers={
                "Stripe-Signature": _sign_stripe_payload(inv_evt, "whsec_test_staffora_secret")
            },
        )
    ).status_code == 200
    invoices = (await client.get("/api/v1/billing/invoices", headers=admin_h)).json()
    assert len(invoices) == 1
    assert invoices[0]["status"] == "paid"

    # Immediate cancellation puts subscription into read-only mode (blocks new employee, keeps read)
    cancel_res = await client.post(
        "/api/v1/billing/subscription/cancel",
        headers=admin_h,
        json={"at_period_end": False, "reason": "Closing seasonal branch"},
    )
    assert cancel_res.status_code == 200
    assert cancel_res.json()["status"] == "cancelled"

    blocked_emp = await client.post(
        "/api/v1/employees",
        headers=admin_h,
        json={
            "first_name": "Blocked",
            "last_name": "Staff",
            "email": "blocked@example.com",
            "address_line_1": "1 St",
            "city": "London",
            "postcode": "W1D 4DU",
            "emergency_contact_name": "Mom",
            "emergency_contact_relationship": "Parent",
            "emergency_contact_phone": "07700900111",
        },
    )
    assert blocked_emp.status_code == 403
    assert (await client.get("/api/v1/employees", headers=admin_h)).status_code == 200

    history = (await client.get("/api/v1/billing/history", headers=admin_h)).json()
    assert len(history) >= 2
    get_settings.cache_clear()
