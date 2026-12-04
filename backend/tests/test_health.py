"""Tests for Staffora API v1 health and readiness endpoints."""

from httpx import AsyncClient


async def test_health_endpoint_returns_ok(client: AsyncClient) -> None:
    response = await client.get("/api/v1/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["application"] == "Staffora"
    assert payload["version"] == "0.1.0"
    assert "X-Request-ID" in response.headers


async def test_readiness_endpoint_reports_unconfigured_dependencies(client: AsyncClient) -> None:
    response = await client.get("/api/v1/health/ready")

    assert response.status_code == 503
    payload = response.json()
    assert payload["status"] == "degraded"
    assert payload["dependencies"]["database"] == "unconfigured"
    assert payload["dependencies"]["redis"] == "unconfigured"
