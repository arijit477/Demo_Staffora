"""Phase 3 tests for contracts, versioning, private document upload/download, and archive."""

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.models import AuditLog

STRONG_PW = "StafforaTest#2026"


async def _create_owner_and_employee(client: AsyncClient) -> tuple[str, str]:
    await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Doc Owner", "email": "docowner@example.com", "password": STRONG_PW},
    )
    token = (
        await client.post(
            "/api/v1/auth/login",
            json={"email": "docowner@example.com", "password": STRONG_PW},
        )
    ).json()["access_token"]
    client.cookies.clear()
    headers = {"Authorization": f"Bearer {token}"}

    await client.post(
        "/api/v1/businesses",
        headers=headers,
        json={
            "name": "Soho Hair Studio",
            "business_type": "Hair Salon",
            "business_email": "soho@example.com",
            "address_line_1": "12 Wardour St",
            "postcode": "W1D 6QF",
        },
    )
    emp = (
        await client.post(
            "/api/v1/employees",
            headers=headers,
            json={
                "first_name": "Oliver",
                "last_name": "Bennett",
                "email": "oliver@example.com",
                "address_line_1": "8 Dean St",
                "city": "London",
                "postcode": "W1D 3RL",
                "emergency_contact_name": "Sarah Bennett",
                "emergency_contact_relationship": "Spouse",
                "emergency_contact_phone": "07700900222",
                "status": "active",
            },
        )
    ).json()
    return token, emp["id"]


async def test_document_validation_versioning_download_and_archive(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    token, emp_id = await _create_owner_and_employee(client)
    headers = {"Authorization": f"Bearer {token}"}

    # Spoofed PDF signature rejected
    bad_pdf = await client.post(
        f"/api/v1/employees/{emp_id}/documents",
        headers=headers,
        files={"file": ("fake.pdf", b"NOT_A_REAL_PDF", "application/pdf")},
        data={"category": "employment_contract", "title": "Spoofed Contract"},
    )
    assert bad_pdf.status_code == 422

    # Valid PDF upload succeeds
    pdf_bytes = b"%PDF-1.4\n%Synthetic test PDF\n"
    up = await client.post(
        f"/api/v1/employees/{emp_id}/documents",
        headers=headers,
        files={"file": ("contract_v1.pdf", pdf_bytes, "application/pdf")},
        data={"category": "employment_contract", "title": "Signed Contract"},
    )
    assert up.status_code == 201
    doc = up.json()
    assert doc["current_version"] == 1

    # Upload v2 preserves v1
    v2_bytes = b"%PDF-1.4\n%Updated PDF v2\n"
    up2 = await client.post(
        f"/api/v1/documents/{doc['id']}/versions",
        headers=headers,
        files={"file": ("contract_v2.pdf", v2_bytes, "application/pdf")},
    )
    assert up2.status_code == 201
    assert up2.json()["current_version"] == 2
    assert len(up2.json()["versions"]) == 2

    # Authorized download returns v2 bytes and logs audit event
    dl = await client.get(f"/api/v1/documents/{doc['id']}/download", headers=headers)
    assert dl.status_code == 200
    assert dl.content == v2_bytes
    assert dl.headers["X-Content-Type-Options"] == "nosniff"

    # Unauthenticated download blocked
    client.cookies.clear()
    unauth_dl = await client.get(f"/api/v1/documents/{doc['id']}/download")
    assert unauth_dl.status_code == 401

    # Archive blocks further download
    arch = await client.post(f"/api/v1/documents/{doc['id']}/archive", headers=headers)
    assert arch.status_code == 200
    assert arch.json()["status"] == "archived"

    blocked_dl = await client.get(f"/api/v1/documents/{doc['id']}/download", headers=headers)
    assert blocked_dl.status_code == 403

    dl_logs = (
        await db_session.scalars(select(AuditLog).where(AuditLog.action == "document.downloaded"))
    ).all()
    assert len(dl_logs) == 1


async def test_contract_creation_and_version_preservation(client: AsyncClient) -> None:
    token, emp_id = await _create_owner_and_employee(client)
    headers = {"Authorization": f"Bearer {token}"}

    created = await client.post(
        f"/api/v1/employees/{emp_id}/contracts",
        headers=headers,
        json={
            "title": "Senior Stylist Contract",
            "contract_type": "permanent",
            "start_date": "2026-02-01",
            "status": "active",
            "notes": "Initial issue",
        },
    )
    assert created.status_code == 201
    contract = created.json()
    assert contract["contract_reference"].startswith("CNT-")
    assert contract["current_version"] == 1

    v2 = await client.post(
        f"/api/v1/contracts/{contract['id']}/versions",
        headers=headers,
        json={"notes": "Updated working hours addendum"},
    )
    assert v2.status_code == 201
    assert v2.json()["current_version"] == 2
    assert len(v2.json()["versions"]) == 2
