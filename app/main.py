"""FastAPI application entry point for RAMPART backend service."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_v1_router
from app.config import Settings, get_settings
from app.database import check_database_connection, engine
from rampart.middleware import RampartMiddleware

logger = logging.getLogger("rampart.app")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan context for startup validation and shutdown cleanup."""
    settings = get_settings()
    logger.info("Starting RAMPART backend %s [env=%s]...", settings.VERSION, settings.ENVIRONMENT)

    # Verify initial database connectivity
    if check_database_connection(engine):
        logger.info("Database connection established successfully.")
    else:
        logger.warning(
            "Database connection failed at startup. Backing store may be initializing."
        )

    yield

    logger.info("Shutting down RAMPART backend...")
    engine.dispose()
    logger.info("Database connection pool disposed.")


def create_app(settings: Settings | None = None) -> FastAPI:
    """Application factory building configured FastAPI instance."""
    cfg = settings or get_settings()

    app = FastAPI(
        title=cfg.PROJECT_NAME,
        version=cfg.VERSION,
        description=(
            "RAMPART — Risk-Aware Monitoring and Protection for Adaptive Rollouts and Treatments. "
            "Safety, pre-rollout validation (Gate), deterministic risk assessment (Guard), "
            "and tamper-evident timeline audit (Chronicle)."
        ),
        openapi_url=f"{cfg.API_V1_STR}/openapi.json",
        docs_url=f"{cfg.API_V1_STR}/docs",
        redoc_url=f"{cfg.API_V1_STR}/redoc",
        lifespan=lifespan,
    )

    # 1. CORS Configuration
    if cfg.CORS_ORIGINS:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=cfg.CORS_ORIGINS,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    # 2. RAMPART ASGI Request Instrumentation Middleware
    app.add_middleware(RampartMiddleware)

    # 3. Global Exception Handler (sanitized error responses)
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.error("Unhandled application exception: %s", type(exc).__name__, exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "detail": "An internal server error occurred. Diagnostic details are suppressed."
            },
        )

    # 4. Mount Master API v1 Router
    app.include_router(api_v1_router, prefix=cfg.API_V1_STR)

    return app


app = create_app()

