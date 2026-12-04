"""Phase 4 tests for leave requests, self-approval block, balances, and schedule integration."""

from datetime import date, timedelta
from decimal import Decimal
from uuid import UUID

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import User
from app.modules.businesses.models import UserBusinessMembership
from app.modules.rbac.models import Role

STRONG_PW = "StafforaTest#2026"


async def test_leave_workflow_self_approval_block_balance_and_schedule_conflict(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Leave Admin", "email": "leaveadmin@example.com", "password": STRONG_PW},
    )
    await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Leave Staff", "email": "leavestaff@example.com", "password": STRONG_PW},
    )
    admin_tok = (
        await client.post(
            "/api/v1/auth/login", json={"email": "leaveadmin@example.com", "password": STRONG_PW}
        )
    ).json()["access_token"]
    client.cookies.clear()
    admin_h = {"Authorization": f"Bearer {admin_tok}"}

    biz = (
        await client.post(
            "/api/v1/businesses",
            headers=admin_h,
            json={
                "name": "Chelsea Bistro",
                "business_type": "Restaurant",
                "business_email": "chelsea@example.com",
                "address_line_1": "20 Kings Rd",
                "postcode": "SW3 4UD",
            },
        )
    ).json()

    staff_u = await db_session.scalar(select(User).where(User.email == "leavestaff@example.com"))
    emp_r = await db_session.scalar(select(Role).where(Role.code == "employee"))
    mgr_r = await db_session.scalar(select(Role).where(Role.code == "manager"))
    assert staff_u and emp_r and mgr_r

    # Give staff_u manager role too to verify self-approval is blocked even with leave.approve!
    db_session.add(
        UserBusinessMembership(
            user_id=staff_u.id,
            business_id=UUID(biz["id"]),
            role_id=mgr_r.id,
            status="active",
        )
    )
    await db_session.commit()

    emp = (
        await client.post(
            "/api/v1/employees",
            headers=admin_h,
            json={
                "first_name": "Leave",
                "last_name": "Staff",
                "email": "leavestaff@example.com",
                "address_line_1": "1 St",
                "city": "London",
                "postcode": "SW3 4UD",
                "emergency_contact_name": "Kin",
                "emergency_contact_relationship": "Parent",
                "emergency_contact_phone": "07700900666",
                "user_id": str(staff_u.id),
                "status": "active",
            },
        )
    ).json()

    # Load leave types and configure balance (20 days)
    types = (await client.get("/api/v1/leave/types", headers=admin_h)).json()
    annual_id = next(t["id"] for t in types if t["code"] == "annual")

    bal = await client.post(
        "/api/v1/leave/balances",
        headers=admin_h,
        json={
            "employee_id": emp["id"],
            "leave_type_id": annual_id,
            "leave_year": 2026,
            "unit": "days",
            "entitled_amount": "20.00",
        },
    )
    assert bal.status_code == 201

    staff_tok = (
        await client.post(
            "/api/v1/auth/login", json={"email": "leavestaff@example.com", "password": STRONG_PW}
        )
    ).json()["access_token"]
    client.cookies.clear()
    staff_h = {"Authorization": f"Bearer {staff_tok}"}

    # Submit 3-day leave request
    req = await client.post(
        "/api/v1/leave/requests",
        headers=staff_h,
        json={
            "leave_type_id": annual_id,
            "start_date": "2026-07-10",
            "end_date": "2026-07-12",
            "reason": "Family trip",
        },
    )
    assert req.status_code == 201
    req_id = req.json()["id"]
    assert Decimal(req.json()["total_days"]) == Decimal("3.00")

    # Pending leave does NOT deduct used_amount
    bals_before = (
        await client.get(f"/api/v1/leave/balances?employee_id={emp['id']}", headers=admin_h)
    ).json()
    assert Decimal(bals_before[0]["used_amount"]) == Decimal("0.00")
    assert Decimal(bals_before[0]["pending_amount"]) == Decimal("3.00")

    # Self-approval blocked even for manager!
    self_app = await client.post(f"/api/v1/leave/requests/{req_id}/approve", headers=staff_h)
    assert self_app.status_code == 403

    # Admin approves leave -> balance deducted once
    app_res = await client.post(
        f"/api/v1/leave/requests/{req_id}/approve",
        headers=admin_h,
        json={"decision_notes": "Enjoy your trip"},
    )
    assert app_res.status_code == 200
    assert app_res.json()["status"] == "approved"

    # Second approval attempt returns 409 Conflict (no double deduction)
    dup_app = await client.post(f"/api/v1/leave/requests/{req_id}/approve", headers=admin_h)
    assert dup_app.status_code == 409

    bals_after = (
        await client.get(f"/api/v1/leave/balances?employee_id={emp['id']}", headers=admin_h)
    ).json()
    assert Decimal(bals_after[0]["used_amount"]) == Decimal("3.00")
    assert Decimal(bals_after[0]["remaining_amount"]) == Decimal("17.00")

    # Scheduling shift during approved leave is blocked
    bad_shift = await client.post(
        "/api/v1/shifts",
        headers=admin_h,
        json={
            "employee_id": emp["id"],
            "role_label": "Server",
            "starts_at": "2026-07-11T09:00:00Z",
            "ends_at": "2026-07-11T17:00:00Z",
            "acknowledge_warnings": True,
        },
    )
    assert bad_shift.status_code == 422
    assert "approved leave" in bad_shift.json()["error"]["message"].lower()
    assert date(2026, 7, 12) > date(2026, 7, 10) + timedelta(days=1)
