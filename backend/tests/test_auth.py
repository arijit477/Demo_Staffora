"""Phase 2 H1 authentication tests."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
from httpx import AsyncClient

from app.core.config import Settings

STRONG_PW = "StafforaTest#2026"


async def test_registration_and_duplicate_rejection(client: AsyncClient) -> None:
    res = await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Amina Patel", "email": "Amina@Example.com", "password": STRONG_PW},
    )
    assert res.status_code == 201
    data = res.json()
    assert data["email"] == "amina@example.com"
    assert data["is_platform_admin"] is False
    assert "password_hash" not in data

    dup = await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Amina Patel", "email": "amina@example.com", "password": STRONG_PW},
    )
    assert dup.status_code == 409


async def test_weak_password_rejected(client: AsyncClient) -> None:
    res = await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Test User", "email": "weak@example.com", "password": "short"},
    )
    assert res.status_code == 422


async def test_login_generic_invalid_and_me_endpoint(client: AsyncClient) -> None:
    await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Samira Khan", "email": "samira@example.com", "password": STRONG_PW},
    )

    bad_pw = await client.post(
        "/api/v1/auth/login",
        json={"email": "samira@example.com", "password": "WrongPassword!1"},
    )
    missing_user = await client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "WrongPassword!1"},
    )
    assert bad_pw.status_code == 401
    assert missing_user.status_code == 401
    assert bad_pw.json()["error"]["message"] == missing_user.json()["error"]["message"]

    ok = await client.post(
        "/api/v1/auth/login",
        json={"email": "samira@example.com", "password": STRONG_PW},
    )
    assert ok.status_code == 200
    body = ok.json()
    assert body["user"]["email"] == "samira@example.com"
    assert "staffora_access" in ok.cookies
    assert "staffora_refresh" in ok.cookies

    me = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {body['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["email"] == "samira@example.com"


async def test_expired_access_token_rejected(client: AsyncClient, test_settings: Settings) -> None:
    past = datetime.now(UTC) - timedelta(minutes=5)
    expired = jwt.encode(
        {
            "sub": str(uuid4()),
            "sid": str(uuid4()),
            "iss": test_settings.jwt_issuer,
            "iat": int((past - timedelta(minutes=15)).timestamp()),
            "exp": int(past.timestamp()),
            "jti": str(uuid4()),
            "typ": "access",
        },
        test_settings.jwt_secret_key,
        algorithm=test_settings.jwt_algorithm,
    )
    res = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired}"})
    assert res.status_code == 401


async def test_refresh_rotation_and_reuse_detection(client: AsyncClient) -> None:
    await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Liam Byrne", "email": "liam@example.com", "password": STRONG_PW},
    )
    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": "liam@example.com", "password": STRONG_PW},
    )
    first_refresh = login_res.json()["refresh_token"]
    csrf = login_res.json()["csrf_token"]

    # First rotation succeeds
    client.cookies.clear()
    rot_res = await client.post("/api/v1/auth/refresh", json={"refresh_token": first_refresh})
    assert rot_res.status_code == 200
    second_refresh = rot_res.json()["refresh_token"]
    assert second_refresh != first_refresh

    # Reusing first_refresh triggers reuse detection and revokes the family
    client.cookies.clear()
    reuse_res = await client.post("/api/v1/auth/refresh", json={"refresh_token": first_refresh})
    assert reuse_res.status_code == 401

    # Second refresh token in the revoked family is now also invalid
    second_try = await client.post("/api/v1/auth/refresh", json={"refresh_token": second_refresh})
    assert second_try.status_code == 401
    assert csrf


async def test_logout_and_logout_all(client: AsyncClient) -> None:
    await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Maya Chen", "email": "maya@example.com", "password": STRONG_PW},
    )
    s1 = (
        await client.post(
            "/api/v1/auth/login", json={"email": "maya@example.com", "password": STRONG_PW}
        )
    ).json()
    s2 = (
        await client.post(
            "/api/v1/auth/login", json={"email": "maya@example.com", "password": STRONG_PW}
        )
    ).json()

    # Logout session 1
    client.cookies.clear()
    out1 = await client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {s1['access_token']}"},
    )
    assert out1.status_code == 200

    me1 = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {s1['access_token']}"},
    )
    assert me1.status_code == 401

    # Session 2 still valid until logout-all
    me2 = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {s2['access_token']}"},
    )
    assert me2.status_code == 200

    out_all = await client.post(
        "/api/v1/auth/logout-all",
        headers={"Authorization": f"Bearer {s2['access_token']}"},
    )
    assert out_all.status_code == 200

    me2_after = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {s2['access_token']}"},
    )
    assert me2_after.status_code == 401
