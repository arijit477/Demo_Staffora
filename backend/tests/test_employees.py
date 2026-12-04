"""Phase 3 tests for employee profiles, lifecycle, employment details, and salary RBAC."""

from datetime import UTC, datetime
from uuid import UUID

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import User
from app.modules.businesses.models import UserBusinessMembership
from app.modules.rbac.models import Role

STRONG_PW = "StafforaTest#2026"


async def _setup_business_with_roles(
    client: AsyncClient, db_session: AsyncSession
) -> tuple[str, str, str, str]:
    await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Biz Owner", "email": "owner3@example.com", "password": STRONG_PW},
    )
    owner_login = await client.post(
        "/api/v1/auth/login", json={"email": "owner3@example.com", "password": STRONG_PW}
    )
    owner_token = owner_login.json()["access_token"]
    client.cookies.clear()

    biz = (
        await client.post(
            "/api/v1/businesses",
            headers={"Authorization": f"Bearer {owner_token}"},
            json={
                "name": "Camden Grill",
                "business_type": "Restaurant",
                "business_email": "grill@example.com",
                "address_line_1": "10 High St",
                "postcode": "NW1 0JH",
            },
        )
    ).json()
    biz_id = biz["id"]

    # Register Manager and Employee users
    await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Floor Manager", "email": "mgr3@example.com", "password": STRONG_PW},
    )
    await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Chef Staff", "email": "emp3@example.com", "password": STRONG_PW},
    )
    mgr_u = await db_session.scalar(select(User).where(User.email == "mgr3@example.com"))
    emp_u = await db_session.scalar(select(User).where(User.email == "emp3@example.com"))
    mgr_r = await db_session.scalar(select(Role).where(Role.code == "manager"))
    emp_r = await db_session.scalar(select(Role).where(Role.code == "employee"))
    assert mgr_u and emp_u and mgr_r and emp_r

    db_session.add_all(
        [
            UserBusinessMembership(
                user_id=mgr_u.id,
                business_id=UUID(biz_id),
                role_id=mgr_r.id,
                status="active",
                joined_at=datetime.now(UTC),
            ),
            UserBusinessMembership(
                user_id=emp_u.id,
                business_id=UUID(biz_id),
                role_id=emp_r.id,
                status="active",
                joined_at=datetime.now(UTC),
            ),
        ]
    )
    await db_session.commit()

    mgr_token = (
        await client.post(
            "/api/v1/auth/login", json={"email": "mgr3@example.com", "password": STRONG_PW}
        )
    ).json()["access_token"]
    client.cookies.clear()
    emp_token = (
        await client.post(
            "/api/v1/auth/login", json={"email": "emp3@example.com", "password": STRONG_PW}
        )
    ).json()["access_token"]
    client.cookies.clear()

    return biz_id, owner_token, mgr_token, emp_token


async def test_employee_lifecycle_search_and_salary_rbac(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    _, owner_token, mgr_token, emp_token = await _setup_business_with_roles(client, db_session)
    owner_h = {"Authorization": f"Bearer {owner_token}"}
    mgr_h = {"Authorization": f"Bearer {mgr_token}"}
    emp_h = {"Authorization": f"Bearer {emp_token}"}

    # Create employee as Business Admin
    created = await client.post(
        "/api/v1/employees",
        headers=owner_h,
        json={
            "first_name": "Zara",
            "last_name": "Ahmed",
            "email": "zara.ahmed@example.com",
            "address_line_1": "22 Baker St",
            "city": "London",
            "postcode": "nw1 6xe",
            "emergency_contact_name": "Imran Ahmed",
            "emergency_contact_relationship": "Brother",
            "emergency_contact_phone": "07700900111",
            "status": "draft",
        },
    )
    assert created.status_code == 201
    emp = created.json()
    assert emp["employee_code"].startswith("EMP-")
    assert emp["postcode"] == "NW1 6XE"

    # Invalid transition draft -> terminated rejected; draft -> active succeeds
    bad_tr = await client.patch(
        f"/api/v1/employees/{emp['id']}/status",
        headers=owner_h,
        json={"status": "terminated"},
    )
    assert bad_tr.status_code == 422

    ok_tr = await client.patch(
        f"/api/v1/employees/{emp['id']}/status",
        headers=owner_h,
        json={"status": "active"},
    )
    assert ok_tr.status_code == 200
    assert ok_tr.json()["status"] == "active"

    # Search & pagination
    search_res = await client.get("/api/v1/employees?search=Zara&status=active", headers=mgr_h)
    assert search_res.status_code == 200
    assert search_res.json()["total"] == 1

    # Owner sets employment details with salary
    put_emp = await client.put(
        f"/api/v1/employees/{emp['id']}/employment",
        headers=owner_h,
        json={
            "employment_type": "full_time",
            "job_title": "Head Chef",
            "department": "Kitchen",
            "start_date": "2026-01-15",
            "working_hours_per_week": "40.00",
            "pay_amount": "34000.00",
            "pay_frequency": "annual",
            "change_summary": "Initial offer terms",
        },
    )
    assert put_emp.status_code == 200
    assert put_emp.json()["pay_amount"] == "34000.00"
    assert put_emp.json()["salary_restricted"] is False

    # Manager can view employment details, but salary is masked and cannot update salary
    mgr_get = await client.get(f"/api/v1/employees/{emp['id']}/employment", headers=mgr_h)
    assert mgr_get.status_code == 200
    assert mgr_get.json()["pay_amount"] is None
    assert mgr_get.json()["salary_restricted"] is True

    mgr_put_salary = await client.put(
        f"/api/v1/employees/{emp['id']}/employment",
        headers=mgr_h,
        json={
            "employment_type": "full_time",
            "job_title": "Head Chef",
            "start_date": "2026-01-15",
            "pay_amount": "99999.00",
            "pay_frequency": "annual",
        },
    )
    assert mgr_put_salary.status_code == 403

    # History preserved
    hist = await client.get(f"/api/v1/employees/{emp['id']}/history", headers=owner_h)
    assert hist.status_code == 200
    assert len(hist.json()) == 1

    # Employee role cannot list directory or view another employee
    assert (await client.get("/api/v1/employees", headers=emp_h)).status_code == 403
    assert (await client.get(f"/api/v1/employees/{emp['id']}", headers=emp_h)).status_code == 403
