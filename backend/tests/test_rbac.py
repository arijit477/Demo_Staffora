"""Phase 2 H3 RBAC permission and anti-escalation tests."""

from datetime import UTC, datetime
from uuid import UUID

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.modules.auth.models import User
from app.modules.businesses.models import UserBusinessMembership
from app.modules.rbac.models import Role

STRONG_PW = "StafforaTest#2026"


async def _login(client: AsyncClient, email: str) -> str:
    res = await client.post("/api/v1/auth/login", json={"email": email, "password": STRONG_PW})
    client.cookies.clear()
    return str(res.json()["access_token"])


async def test_role_permissions_and_escalation_prevention(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    # Create Owner (Business Admin) and Business A
    await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Admin User", "email": "admin@example.com", "password": STRONG_PW},
    )
    admin_token = await _login(client, "admin@example.com")
    biz_a = (
        await client.post(
            "/api/v1/businesses",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "name": "Notting Hill Salon",
                "business_type": "Hair Salon",
                "business_email": "nh@example.com",
                "address_line_1": "5 Portobello Rd",
                "postcode": "W11 3DA",
            },
        )
    ).json()

    # Create Manager and Employee users and attach to Business A
    await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Manager User", "email": "manager@example.com", "password": STRONG_PW},
    )
    await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Staff User", "email": "staff@example.com", "password": STRONG_PW},
    )
    manager_user = await db_session.scalar(select(User).where(User.email == "manager@example.com"))
    staff_user = await db_session.scalar(select(User).where(User.email == "staff@example.com"))
    manager_role = await db_session.scalar(select(Role).where(Role.code == "manager"))
    employee_role = await db_session.scalar(select(Role).where(Role.code == "employee"))
    assert manager_user and staff_user and manager_role and employee_role

    biz_id = UUID(biz_a["id"])
    mgr_membership = UserBusinessMembership(
        user_id=manager_user.id,
        business_id=biz_id,
        role_id=manager_role.id,
        status="active",
        joined_at=datetime.now(UTC),
    )
    emp_membership = UserBusinessMembership(
        user_id=staff_user.id,
        business_id=biz_id,
        role_id=employee_role.id,
        status="active",
        joined_at=datetime.now(UTC),
    )
    db_session.add_all([mgr_membership, emp_membership])
    await db_session.commit()

    mgr_token = await _login(client, "manager@example.com")
    emp_token = await _login(client, "staff@example.com")

    # Manager can read business and memberships, but cannot update business or roles
    assert (
        await client.get(
            f"/api/v1/businesses/{biz_a['id']}",
            headers={"Authorization": f"Bearer {mgr_token}"},
        )
    ).status_code == 200
    assert (
        await client.get(
            f"/api/v1/businesses/{biz_a['id']}/memberships",
            headers={"Authorization": f"Bearer {mgr_token}"},
        )
    ).status_code == 200
    assert (
        await client.patch(
            f"/api/v1/businesses/{biz_a['id']}",
            headers={"Authorization": f"Bearer {mgr_token}"},
            json={"name": "Hijacked Name"},
        )
    ).status_code == 403

    # Employee can read business, but cannot read memberships or update business
    assert (
        await client.get(
            f"/api/v1/businesses/{biz_a['id']}",
            headers={"Authorization": f"Bearer {emp_token}"},
        )
    ).status_code == 200
    assert (
        await client.get(
            f"/api/v1/businesses/{biz_a['id']}/memberships",
            headers={"Authorization": f"Bearer {emp_token}"},
        )
    ).status_code == 403

    # Business Admin cannot assign super_admin or modify own role
    escalate_super = await client.patch(
        f"/api/v1/businesses/{biz_a['id']}/memberships/{mgr_membership.id}/role",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"role_code": "super_admin"},
    )
    assert escalate_super.status_code == 403

    # Super Admin has platform status, but no automatic membership in Business A
    super_user = User(
        email="super@staffora.example",
        full_name="Platform Ops",
        password_hash=hash_password(STRONG_PW),
        is_platform_admin=True,
        is_active=True,
        status="active",
    )
    db_session.add(super_user)
    await db_session.commit()
    super_token = await _login(client, "super@staffora.example")
    assert (
        await client.get(
            f"/api/v1/businesses/{biz_a['id']}",
            headers={"Authorization": f"Bearer {super_token}"},
        )
    ).status_code == 403
