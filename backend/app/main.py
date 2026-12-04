"""FastAPI application factory and entry point."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_v1_router
from app.core.config import Settings, get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from app.database.session import close_db_engine, init_db_engine
from app.middleware.request_id import RequestIDMiddleware
from app.middleware.security_headers import SecurityHeadersMiddleware


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Manage startup and shutdown of database and infrastructure resources."""
    settings = get_settings()
    init_db_engine(settings)
    try:
        yield
    finally:
        await close_db_engine()


def create_app(settings: Settings | None = None) -> FastAPI:
    """Construct and configure the Staffora FastAPI application."""
    cfg = settings or get_settings()
    configure_logging("DEBUG" if cfg.app_debug else "INFO")

    app = FastAPI(
        title=f"{cfg.app_name} API",
        version=cfg.app_version,
        description="Multi-tenant HR and employee compliance SaaS platform for UK SMBs.",
        openapi_url=f"{cfg.api_v1_prefix}/openapi.json",
        docs_url=f"{cfg.api_v1_prefix}/docs",
        redoc_url=f"{cfg.api_v1_prefix}/redoc",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)

    register_exception_handlers(app)
    app.include_router(api_v1_router, prefix=cfg.api_v1_prefix)

    return app


app = create_app()
