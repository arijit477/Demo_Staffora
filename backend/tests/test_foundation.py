"""Tests for configuration, routing, error handling, and security placeholders."""

from fastapi import APIRouter
from httpx import ASGITransport, AsyncClient

from app.core.config import Settings
from app.core.exceptions import NotFoundError
from app.main import create_app


def test_placeholder_urls_are_treated_as_unconfigured() -> None:
    settings = Settings(
        database_url="postgresql+asyncpg://REPLACE_USER:REPLACE_PASSWORD@host/db",
        redis_url="   ",
    )
    assert settings.database_url is None
    assert settings.redis_url is None


async def test_unknown_route_returns_standard_error_envelope(client: AsyncClient) -> None:
    response = await client.get("/api/v1/does-not-exist")

    assert response.status_code == 404
    payload = response.json()
    assert payload["error"]["code"] == "RESOURCE_NOT_FOUND"
    assert payload["error"]["request_id"] is not None


async def test_domain_exception_maps_to_structured_error_envelope(test_settings: Settings) -> None:
    app = create_app(test_settings)
    test_router = APIRouter()

    @test_router.get("/api/v1/_test-not-found")
    async def trigger_not_found() -> None:
        raise NotFoundError("Employee record not found.")

    app.include_router(test_router)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as ac:
        response = await ac.get("/api/v1/_test-not-found", headers={"X-Request-ID": "req-123"})

    assert response.status_code == 404
    assert response.json() == {
        "error": {
            "code": "RESOURCE_NOT_FOUND",
            "message": "Employee record not found.",
            "request_id": "req-123",
        }
    }


async def test_protected_endpoints_fail_closed_without_auth(client: AsyncClient) -> None:
    me_res = await client.get("/api/v1/auth/me")
    biz_res = await client.get("/api/v1/businesses")
    assert me_res.status_code == 401
    assert biz_res.status_code == 401
