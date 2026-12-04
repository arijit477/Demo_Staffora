"""Phase 3 tests for RTW, visa records, expiry tiers, reminders, and HR dashboard."""

from datetime import date, timedelta

from httpx import AsyncClient

from app.modules.compliance.expiry import classify_rtw_status, classify_target_date

STRONG_PW = "StafforaTest#2026"


def test_centralized_expiry_classification() -> None:
    today = date(2026, 12, 4)
    assert classify_target_date(None, today=today) == "missing_follow_up"
    assert classify_target_date(today - timedelta(days=1), today=today) == "expired"
    assert classify_target_date(today + timedelta(days=5), today=today) == "due_7_days"
    assert classify_target_date(today + timedelta(days=20), today=today) == "due_30_days"
    assert classify_target_date(today + timedelta(days=45), today=today) == "due_60_days"
    assert classify_target_date(today + timedelta(days=80), today=today) == "due_90_days"
    assert classify_target_date(today + timedelta(days=120), today=today) == "ok"

    assert (
        classify_rtw_status(
            outcome="further_review_required",
            follow_up_date=today + timedelta(days=60),
            expiry_date=None,
            today=today,
        )
        == "awaiting_review"
    )


async def test_compliance_dashboard_and_reminder_lifecycle(client: AsyncClient) -> None:
    await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Comp Admin", "email": "compadmin@example.com", "password": STRONG_PW},
    )
    token = (
        await client.post(
            "/api/v1/auth/login",
            json={"email": "compadmin@example.com", "password": STRONG_PW},
        )
    ).json()["access_token"]
    client.cookies.clear()
    headers = {"Authorization": f"Bearer {token}"}

    await client.post(
        "/api/v1/businesses",
        headers=headers,
        json={
            "name": "Hackney Bakery",
            "business_type": "Cafe / Bakery",
            "business_email": "bakery@example.com",
            "address_line_1": "3 Mare St",
            "postcode": "E8 4RP",
        },
    )
    emp = (
        await client.post(
            "/api/v1/employees",
            headers=headers,
            json={
                "first_name": "Priya",
                "last_name": "Nair",
                "email": "priya@example.com",
                "address_line_1": "44 Dalston Ln",
                "city": "London",
                "postcode": "E8 3AZ",
                "emergency_contact_name": "Raj Nair",
                "emergency_contact_relationship": "Parent",
                "emergency_contact_phone": "07700900333",
                "status": "active",
            },
        )
    ).json()
    emp_id = emp["id"]

    # Create RTW and Visa records
    rtw = await client.post(
        f"/api/v1/employees/{emp_id}/right-to-work",
        headers=headers,
        json={
            "check_date": "2026-11-01",
            "check_method": "online_check",
            "outcome": "recorded_satisfactory",
            "follow_up_date": (date.today() + timedelta(days=5)).isoformat(),
        },
    )
    assert rtw.status_code == 201
    assert "does not constitute legal" in rtw.json()["disclaimer"].lower()

    visa = await client.post(
        f"/api/v1/employees/{emp_id}/visa-records",
        headers=headers,
        json={
            "permission_category": "Work Visa",
            "visa_type": "Skilled Worker",
            "expiry_date": (date.today() - timedelta(days=2)).isoformat(),
            "status": "active",
        },
    )
    assert visa.status_code == 201
    assert visa.json()["expiry_status"] == "expired"

    # Compliance overview reflects urgent & upcoming items
    overview = await client.get("/api/v1/compliance/overview", headers=headers)
    assert overview.status_code == 200
    ov_data = overview.json()
    assert len(ov_data["urgent"]) >= 1
    assert len(ov_data["upcoming"]) >= 1
    assert len(ov_data["recent_activity"]) == 2

    # Create overdue reminder and complete it
    rem = await client.post(
        "/api/v1/reminders",
        headers=headers,
        json={
            "employee_id": emp_id,
            "title": "Follow up expired visa record",
            "reminder_type": "visa_expiry",
            "due_date": (date.today() - timedelta(days=1)).isoformat(),
            "priority": "urgent",
        },
    )
    assert rem.status_code == 201
    rem_id = rem.json()["id"]
    assert rem.json()["is_overdue"] is True

    dash = await client.get("/api/v1/dashboard/hr-overview", headers=headers)
    assert dash.status_code == 200
    assert dash.json()["total_employees"] == 1
    assert dash.json()["active_employees"] == 1
    assert dash.json()["expired_compliance_records"] == 1
    assert dash.json()["overdue_reminders"] == 1

    done = await client.post(
        f"/api/v1/reminders/{rem_id}/complete",
        headers=headers,
        json={"completion_notes": "New share code requested from employee"},
    )
    assert done.status_code == 200
    assert done.json()["status"] == "completed"
    assert done.json()["completion_notes"] == "New share code requested from employee"
