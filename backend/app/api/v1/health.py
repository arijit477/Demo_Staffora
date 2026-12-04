"""Health and readiness endpoints for Staffora API v1."""

from typing import Literal

from fastapi import APIRouter, Response, status
from pydantic import BaseModel
from redis.asyncio import from_url as redis_from_url
from sqlalchemy import text

from app.core.config import get_settings
from app.core.metrics import metrics_registry
from app.database.session import get_db_engine

router = APIRouter(tags=["Health"])

DependencyState = Literal["healthy", "unconfigured", "unavailable"]


class HealthResponse(BaseModel):
    """Liveness response payload."""

    status: Literal["ok"]
    application: str
    version: str
    environment: str


class ReadinessResponse(BaseModel):
    """Readiness response payload reflecting actual dependency state."""

    status: Literal["ready", "degraded"]
    application: str
    version: str
    dependencies: dict[str, DependencyState]


async def _check_database() -> DependencyState:
    engine = get_db_engine()
    if engine is None:
        return "unconfigured"
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return "healthy"
    except Exception:
        return "unavailable"


async def _check_redis() -> DependencyState:
    settings = get_settings()
    if not settings.redis_url:
        return "unconfigured"
    client = None
    try:
        client = redis_from_url(settings.redis_url, socket_connect_timeout=1.5, socket_timeout=1.5)
        await client.ping()
        return "healthy"
    except Exception:
        return "unavailable"
    finally:
        if client is not None:
            await client.aclose()


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Application liveness check",
    description="Returns basic application status, name, and API version.",
)
async def get_health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        application=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
    )


@router.get(
    "/health/live",
    response_model=HealthResponse,
    summary="Application liveness alias",
)
async def get_health_live() -> HealthResponse:
    return await get_health()


@router.get(
    "/metrics",
    summary="Operational metrics snapshot",
    description="Low-cardinality operational counters for monitoring.",
)
async def get_metrics() -> dict[str, int]:
    return metrics_registry.snapshot()


@router.get(
    "/health/ready",
    response_model=ReadinessResponse,
    summary="Dependency readiness check",
    description="Verifies database and Redis connectivity without falsely reporting healthy.",
)
async def get_readiness(response: Response) -> ReadinessResponse:
    settings = get_settings()
    db_state = await _check_database()
    redis_state = await _check_redis()

    all_healthy = db_state == "healthy" and redis_state == "healthy"
    if not all_healthy:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return ReadinessResponse(
        status="ready" if all_healthy else "degraded",
        application=settings.app_name,
        version=settings.app_version,
        dependencies={
            "database": db_state,
            "redis": redis_state,
        },
    )
