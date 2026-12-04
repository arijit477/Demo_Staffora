"""Phase 4 tests for attendance clock-in/out, breaks, lateness, corrections, and concurrency."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.attendance.service import classify_clock_in_status
from app.modules.auth.models import User
from app.modules.businesses.models import UserBusinessMembership
from app.modules.rbac.models import Role

STRONG_PW = "StafforaTest#2026"


def test_lateness_classification_uses_configurable_grace() -> None:
    start = datetime(2026, 12, 4, 9, 0, tzinfo=UTC)
    assert (
        classify_clock_in_status(
            clock_in_at=start + timedelta(minutes=4), shift_starts_at=start, grace_minutes=5
        )
        == "present"
    )
    assert (
        classify_clock_in_status(
            clock_in_at=start + timedelta(minutes=6), shift_starts_at=start, grace_minutes=5
        )
        == "late"
    )


async def test_attendance_lifecycle_breaks_corrections_and_duplicate_block(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    # Register Business Admin + Employee
    await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Att Admin", "email": "attadmin@example.com", "password": STRONG_PW},
    )
    await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Att Staff", "email": "attstaff@example.com", "password": STRONG_PW},
    )
    admin_tok = (
        await client.post(
            "/api/v1/auth/login", json={"email": "attadmin@example.com", "password": STRONG_PW}
        )
    ).json()["access_token"]
    client.cookies.clear()
    admin_h = {"Authorization": f"Bearer {admin_tok}"}

    biz = (
        await client.post(
            "/api/v1/businesses",
            headers=admin_h,
            json={
                "name": "Mayfair Salon",
                "business_type": "Hair Salon",
                "business_email": "mayfair@example.com",
                "address_line_1": "15 Bond St",
                "postcode": "W1S 4PY",
            },
        )
    ).json()

    staff_u = await db_session.scalar(select(User).where(User.email == "attstaff@example.com"))
    emp_role = await db_session.scalar(select(Role).where(Role.code == "employee"))
    assert staff_u and emp_role
    db_session.add(
        UserBusinessMembership(
            user_id=staff_u.id,
            business_id=UUID(biz["id"]),
            role_id=emp_role.id,
            status="active",
        )
    )
    await db_session.commit()

    emp = (
        await client.post(
            "/api/v1/employees",
            headers=admin_h,
            json={
                "first_name": "Att",
                "last_name": "Staff",
                "email": "attstaff@example.com",
                "address_line_1": "1 St",
                "city": "London",
                "postcode": "W1S 4PY",
                "emergency_contact_name": "Kin",
                "emergency_contact_relationship": "Parent",
                "emergency_contact_phone": "07700900555",
                "user_id": str(staff_u.id),
                "status": "active",
            },
        )
    ).json()

    now = datetime.now(UTC)
    sh = (
        await client.post(
            "/api/v1/shifts",
            headers=admin_h,
            json={
                "employee_id": emp["id"],
                "role_label": "Stylist",
                "starts_at": (now - timedelta(minutes=10)).isoformat(),
                "ends_at": (now + timedelta(hours=6)).isoformat(),
            },
        )
    ).json()
    await client.post(f"/api/v1/shifts/{sh['id']}/publish", headers=admin_h)

    staff_tok = (
        await client.post(
            "/api/v1/auth/login", json={"email": "attstaff@example.com", "password": STRONG_PW}
        )
    ).json()["access_token"]
    client.cookies.clear()
    staff_h = {"Authorization": f"Bearer {staff_tok}"}

    # Clock in
    ci = await client.post(
        "/api/v1/attendance/clock-in", headers=staff_h, json={"shift_id": sh["id"]}
    )
    assert ci.status_code == 201
    att_id = ci.json()["id"]

    # Duplicate clock-in blocked (409)
    dup_ci = await client.post(
        "/api/v1/attendance/clock-in", headers=staff_h, json={"shift_id": sh["id"]}
    )
    assert dup_ci.status_code == 409

    # Break start & end
    bs = await client.post(
        "/api/v1/attendance/break-start", headers=staff_h, json={"is_paid": False}
    )
    assert bs.status_code == 200
    assert bs.json()["status"] == "on_break"

    # Cannot clock out while break is open
    bad_co = await client.post("/api/v1/attendance/clock-out", headers=staff_h)
    assert bad_co.status_code == 422

    be = await client.post("/api/v1/attendance/break-end", headers=staff_h)
    assert be.status_code == 200
    assert len(be.json()["breaks"]) == 1

    co = await client.post("/api/v1/attendance/clock-out", headers=staff_h)
    assert co.status_code == 200
    assert co.json()["status"] == "completed"

    # Employee cannot self-correct attendance (403)
    self_corr = await client.post(
        f"/api/v1/attendance/{att_id}/corrections",
        headers=staff_h,
        json={"status": "present", "reason": "Attempt self edit"},
    )
    assert self_corr.status_code == 403

    # Manager/Admin correction preserves original timestamps
    corr = await client.post(
        f"/api/v1/attendance/{att_id}/corrections",
        headers=admin_h,
        json={
            "clock_in_at": (now - timedelta(minutes=12)).isoformat(),
            "reason": "Door keypad delay",
        },
    )
    assert corr.status_code == 200
    assert len(corr.json()["corrections"]) == 1
    assert corr.json()["original_clock_in_at"] != corr.json()["clock_in_at"]
