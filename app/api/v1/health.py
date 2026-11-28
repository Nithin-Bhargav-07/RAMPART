"""Health and readiness check endpoints.

Health: indicates process is responsive.
Readiness: indicates backing dependencies (e.g. PostgreSQL) are connected and operational.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Request, Response, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.database import check_database_connection, get_db
from app.demo.state import is_demo_mode_active

router = APIRouter(tags=["Health & Readiness"])


class MonitoringWorkerStatusResponse(BaseModel):
    """Safe lifecycle status for the background Guard monitoring worker."""

    state: str  # DISABLED | RUNNING | STOPPED | UNAVAILABLE
    enabled: bool
    is_running: bool
    poll_interval_seconds: float
    window_minutes: int
    started_at: Optional[datetime] = None
    last_cycle_at: Optional[datetime] = None
    last_cycle_evaluated_rollouts: int = 0
    last_error: Optional[str] = None
    last_error_type: Optional[str] = None
    last_error_at: Optional[datetime] = None


@router.get("/health", status_code=status.HTTP_200_OK)
def health_check(settings: Settings = Depends(get_settings)) -> Dict[str, str]:
    """Liveness probe confirming the application process is running."""
    return {
        "status": "ok",
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT,
        "operating_mode": "DEMO" if is_demo_mode_active(settings) else settings.OPERATING_MODE,
    }


@router.get("/ready")
def readiness_check(
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> Dict[str, Any]:
    """Readiness probe verifying database connectivity."""
    is_ready = check_database_connection(db.get_bind())
    bind = db.get_bind()
    db_target = None
    if bind and hasattr(bind, "url"):
        db_target = str(bind.url.database) if bind.url.database else str(bind.url)

    if not is_ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {
            "status": "not_ready",
            "database": "disconnected",
            "database_target": db_target,
        }

    response.status_code = status.HTTP_200_OK
    return {
        "status": "ready",
        "database": "connected",
        "database_target": db_target,
        "environment": settings.ENVIRONMENT,
        "operating_mode": "DEMO" if is_demo_mode_active(settings) else settings.OPERATING_MODE,
    }


@router.get(
    "/health/monitoring-worker",
    response_model=MonitoringWorkerStatusResponse,
    summary="Retrieve background monitoring worker lifecycle status",
)
def monitoring_worker_status(
    request: Request,
    settings: Settings = Depends(get_settings),
) -> MonitoringWorkerStatusResponse:
    """Report whether continuous Guard monitoring is disabled, running, stopped, or unavailable."""
    worker = getattr(request.app.state, "monitoring_worker", None)
    if worker is None:
        return MonitoringWorkerStatusResponse(
            state="UNAVAILABLE" if settings.MONITORING_WORKER_ENABLED else "DISABLED",
            enabled=settings.MONITORING_WORKER_ENABLED,
            is_running=False,
            poll_interval_seconds=settings.MONITORING_WORKER_POLL_INTERVAL_SECONDS,
            window_minutes=settings.MONITORING_WORKER_WINDOW_MINUTES,
        )

    return MonitoringWorkerStatusResponse(**worker.status())

