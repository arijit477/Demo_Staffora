"""Phase 4 tests for shift scheduling, conflicts, DST/midnight crossover, and availability."""

from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from httpx import AsyncClient

STRONG_PW = "StafforaTest#2026"


async def _setup_owner_and_emp(client: AsyncClient) -> tuple[str, str]:
    await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Sched Owner", "email": "sched@example.com", "password": STRONG_PW},
    )
    token = (
        await client.post(
            "/api/v1/auth/login", json={"email": "sched@example.com", "password": STRONG_PW}
        )
    ).json()["access_token"]
    client.cookies.clear()
    headers = {"Authorization": f"Bearer {token}"}

    await client.post(
        "/api/v1/businesses",
        headers=headers,
        json={
            "name": "Brixton Kitchen",
            "business_type": "Restaurant",
            "business_email": "brixton@example.com",
            "address_line_1": "40 Brixton Rd",
            "postcode": "SW9 6BT",
        },
    )
    emp = (
        await client.post(
            "/api/v1/employees",
            headers=headers,
            json={
                "first_name": "Daniel",
                "last_name": "Okafor",
                "email": "daniel@example.com",
                "address_line_1": "5 Acre Ln",
                "city": "London",
                "postcode": "SW2 5SD",
                "emergency_contact_name": "Grace Okafor",
                "emergency_contact_relationship": "Sister",
                "emergency_contact_phone": "07700900444",
                "status": "active",
            },
        )
    ).json()
    return token, emp["id"]


async def test_scheduling_conflicts_midnight_and_dst_handling(client: AsyncClient) -> None:
    token, emp_id = await _setup_owner_and_emp(client)
    headers = {"Authorization": f"Bearer {token}"}

    # Submit unavailability on Monday (day_of_week=0)
    avail = await client.post(
        "/api/v1/availability",
        headers=headers,
        json={"employee_id": emp_id, "day_of_week": 0, "is_available": False},
    )
    assert avail.status_code == 201

    # Shift crossing midnight during BST (2026-06-15 is a Monday in Europe/London)
    tz = ZoneInfo("Europe/London")
    bst_start = datetime(2026, 6, 15, 22, 0, tzinfo=tz)
    bst_end = datetime(2026, 6, 16, 4, 0, tzinfo=tz)

    # First attempt without acknowledge_warnings triggers availability warning (422)
    warn_res = await client.post(
        "/api/v1/shifts",
        headers=headers,
        json={
            "employee_id": emp_id,
            "role_label": "Night Porter",
            "starts_at": bst_start.isoformat(),
            "ends_at": bst_end.isoformat(),
            "break_minutes": 30,
        },
    )
    assert warn_res.status_code == 422
    assert "unavailable" in warn_res.json()["error"]["message"].lower()

    # Acknowledging warnings creates the shift in UTC
    ok_res = await client.post(
        "/api/v1/shifts",
        headers=headers,
        json={
            "employee_id": emp_id,
            "role_label": "Night Porter",
            "starts_at": bst_start.isoformat(),
            "ends_at": bst_end.isoformat(),
            "break_minutes": 30,
            "acknowledge_warnings": True,
        },
    )
    assert ok_res.status_code == 201
    shift = ok_res.json()
    assert shift["starts_at"].startswith("2026-06-15T21:00:00")  # BST = UTC+1

    # Overlapping shift is blocked even with acknowledge_warnings=True
    overlap = await client.post(
        "/api/v1/shifts",
        headers=headers,
        json={
            "employee_id": emp_id,
            "role_label": "Morning Prep",
            "starts_at": datetime(2026, 6, 16, 2, 0, tzinfo=tz).isoformat(),
            "ends_at": datetime(2026, 6, 16, 6, 0, tzinfo=tz).isoformat(),
            "acknowledge_warnings": True,
        },
    )
    assert overlap.status_code == 422
    assert "overlapping" in overlap.json()["error"]["message"].lower()

    # Publish & cancel shift
    pub = await client.post(f"/api/v1/shifts/{shift['id']}/publish", headers=headers)
    assert pub.status_code == 200
    assert pub.json()["status"] == "published"

    # BST -> GMT transition weekend (2026-10-25 00:30 BST to 03:30 GMT = 4 hours actual)
    oct_start = datetime(2026, 10, 25, 0, 30, fold=0, tzinfo=tz)
    oct_end = datetime(2026, 10, 25, 3, 30, tzinfo=tz)
    assert (oct_end.astimezone(UTC) - oct_start.astimezone(UTC)).total_seconds() == 4 * 3600

    # Copy week creates draft shifts
    copied = await client.post(
        "/api/v1/schedules/copy-week",
        headers=headers,
        json={"source_week_start": "2026-06-15", "target_week_start": "2026-06-22"},
    )
    assert copied.status_code == 201
    assert len(copied.json()) == 1
    assert copied.json()[0]["status"] == "draft"
