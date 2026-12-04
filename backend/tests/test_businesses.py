"""Phase 2 H2 business onboarding, membership, and context-switching tests."""

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.businesses.models import Business

STRONG_PW = "StafforaTest#2026"


async def _register_and_login(client: AsyncClient, full_name: str, email: str) -> str:
    await client.post(
        "/api/v1/auth/register",
        json={"full_name": full_name, "email": email, "password": STRONG_PW},
    )
    res = await client.post("/api/v1/auth/login", json={"email": email, "password": STRONG_PW})
    client.cookies.clear()
    return str(res.json()["access_token"])


async def test_business_creation_owner_membership_and_updates(client: AsyncClient) -> None:
    token = await _register_and_login(client, "Tariq Mahmood", "tariq@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    created = await client.post(
        "/api/v1/businesses",
        headers=headers,
        json={
            "name": "Soho Barber Co",
            "business_type": "Barbershop",
            "business_email": "hello@sohobarber.example",
            "contact_number": "02079460123",
            "address_line_1": "14 Brewer Street",
            "city": "London",
            "postcode": "w1f 0sh",
        },
    )
    assert created.status_code == 201
    biz = created.json()
    assert biz["country"] == "GB"
    assert biz["postcode"] == "W1F 0SH"
    assert biz["role_code"] == "business_admin"

    listed = await client.get("/api/v1/businesses", headers=headers)
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    fetched = await client.get(f"/api/v1/businesses/{biz['id']}", headers=headers)
    assert fetched.status_code == 200
    assert fetched.json()["name"] == "Soho Barber Co"

    updated = await client.patch(
        f"/api/v1/businesses/{biz['id']}",
        headers=headers,
        json={"name": "Soho Barber & Grooming"},
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Soho Barber & Grooming"


async def test_business_creation_rolls_back_on_partial_failure(
    client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    token = await _register_and_login(client, "Rollback User", "rollback@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    async def _fail_audit(*args: object, **kwargs: object) -> None:
        raise RuntimeError("Simulated audit failure")

    monkeypatch.setattr("app.modules.businesses.service.record_audit_event", _fail_audit)

    with pytest.raises(RuntimeError, match="Simulated audit failure"):
        await client.post(
            "/api/v1/businesses",
            headers=headers,
            json={
                "name": "Failing Bistro",
                "business_type": "Restaurant",
                "business_email": "bistro@example.com",
                "address_line_1": "1 High Street",
                "postcode": "SW1A 1AA",
            },
        )

    count = (await db_session.scalars(select(Business))).all()
    assert len(count) == 0


async def test_multiple_memberships_and_unauthorized_access_blocked(client: AsyncClient) -> None:
    owner_a = await _register_and_login(client, "Owner A", "ownera@example.com")
    owner_b = await _register_and_login(client, "Owner B", "ownerb@example.com")

    biz1 = (
        await client.post(
            "/api/v1/businesses",
            headers={"Authorization": f"Bearer {owner_a}"},
            json={
                "name": "Camden Spice",
                "business_type": "Restaurant",
                "business_email": "camden@example.com",
                "address_line_1": "22 Camden High St",
                "postcode": "NW1 0JH",
            },
        )
    ).json()

    biz2 = (
        await client.post(
            "/api/v1/businesses",
            headers={"Authorization": f"Bearer {owner_a}"},
            json={
                "name": "Hackney Cuts",
                "business_type": "Hair Salon",
                "business_email": "hackney@example.com",
                "address_line_1": "9 Mare St",
                "postcode": "E8 4RP",
            },
        )
    ).json()

    # Owner A switches between their two businesses
    sw1 = await client.post(
        f"/api/v1/businesses/{biz1['id']}/switch",
        headers={"Authorization": f"Bearer {owner_a}"},
    )
    assert sw1.status_code == 200
    assert sw1.json()["active_business"]["id"] == biz1["id"]

    sw2 = await client.post(
        f"/api/v1/businesses/{biz2['id']}/switch",
        headers={"Authorization": f"Bearer {owner_a}"},
    )
    assert sw2.status_code == 200
    assert sw2.json()["active_business"]["id"] == biz2["id"]

    # Owner B cannot access or switch to Owner A's businesses
    unauth_get = await client.get(
        f"/api/v1/businesses/{biz1['id']}",
        headers={"Authorization": f"Bearer {owner_b}"},
    )
    unauth_switch = await client.post(
        f"/api/v1/businesses/{biz1['id']}/switch",
        headers={"Authorization": f"Bearer {owner_b}"},
    )
    assert unauth_get.status_code == 403
    assert unauth_switch.status_code == 403
