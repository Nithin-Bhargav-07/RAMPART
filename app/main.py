"""FastAPI application entry point for RAMPART backend service."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncGenerator

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.v1.router import api_v1_router
from app.auth.demo_user import ensure_demo_user_provisioned
from app.config import Settings, get_settings
from app.database import SessionLocal, check_database_connection, engine
from app.services.errors import ChronicleWriteError
from app.services.monitoring_worker import MonitoringWorker
from rampart.middleware import RampartMiddleware

logger = logging.getLogger("rampart.app")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan context for startup validation and shutdown cleanup."""
    settings = getattr(app.state, "settings", None) or get_settings()
    logger.info("Starting RAMPART backend %s [env=%s]...", settings.VERSION, settings.ENVIRONMENT)

    # Verify initial database connectivity
    target_engine = getattr(app.state, "engine", None) or engine
    session_factory = getattr(app.state, "session_factory", None) or SessionLocal
    if check_database_connection(target_engine):
        logger.info("Database connection established successfully.")
        ensure_demo_user_provisioned(settings, session_factory=session_factory)
    else:
        logger.warning(
            "Database connection failed at startup. Backing store may be initializing."
        )

    monitoring_worker: MonitoringWorker | None = None
    if settings.MONITORING_WORKER_ENABLED:
        monitoring_worker = MonitoringWorker(
            settings=settings,
            poll_interval_seconds=settings.MONITORING_WORKER_POLL_INTERVAL_SECONDS,
            window_minutes=settings.MONITORING_WORKER_WINDOW_MINUTES,
        )
        monitoring_worker.start()
        logger.info(
            "Background monitoring worker enabled (interval=%ss, window=%smin).",
            settings.MONITORING_WORKER_POLL_INTERVAL_SECONDS,
            settings.MONITORING_WORKER_WINDOW_MINUTES,
        )
    else:
        logger.info("Background monitoring worker disabled (MONITORING_WORKER_ENABLED=false).")

    app.state.monitoring_worker = monitoring_worker

    yield

    logger.info("Shutting down RAMPART backend...")
    if monitoring_worker is not None:
        monitoring_worker.stop()
        logger.info("Background monitoring worker stopped.")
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

    # Preserve the exact settings used to build this app so the lifespan hook
    # and status endpoints observe the same configuration.
    app.state.settings = cfg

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
    @app.exception_handler(ChronicleWriteError)
    async def chronicle_write_error_handler(
        request: Request, exc: ChronicleWriteError
    ) -> JSONResponse:
        logger.error(
            "Chronicle write failure on %s %s.",
            request.method,
            request.url.path,
            exc_info=True,
        )
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "detail": (
                    "Audit evidence could not be written to the Chronicle journal; "
                    "the operation was not confirmed."
                )
            },
        )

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

    # 5. Serve compiled React SPA in single-origin production builds
    dist_dir = Path(__file__).resolve().parent.parent / "frontend" / "dist"
    index_html = dist_dir / "index.html"
    if index_html.is_file():
        assets_dir = dist_dir / "assets"
        if assets_dir.is_dir():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="frontend-assets")

        @app.get("/{full_path:path}", include_in_schema=False)
        async def serve_spa(full_path: str) -> FileResponse:
            if full_path == "api" or full_path.startswith("api/"):
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not Found")

            if full_path:
                candidate = (dist_dir / full_path).resolve()
                if candidate.parent == dist_dir and candidate.is_file():
                    return FileResponse(candidate)

            return FileResponse(index_html)

    return app


app = create_app()

