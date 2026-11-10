"""Health and readiness check endpoints.

Health: indicates process is responsive.
Readiness: indicates backing dependencies (e.g. PostgreSQL) are connected and operational.
"""

from __future__ import annotations

from typing import Dict

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.database import check_database_connection, get_db

router = APIRouter(tags=["Health & Readiness"])


@router.get("/health", status_code=status.HTTP_200_OK)
def health_check(settings: Settings = Depends(get_settings)) -> Dict[str, str]:
    """Liveness probe confirming the application process is running."""
    return {
        "status": "ok",
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT,
    }


@router.get("/ready")
def readiness_check(
    response: Response,
    db: Session = Depends(get_db),
) -> Dict[str, str]:
    """Readiness probe verifying database connectivity."""
    is_ready = check_database_connection(db.get_bind())
    if not is_ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {
            "status": "not_ready",
            "database": "disconnected",
        }

    response.status_code = status.HTTP_200_OK
    return {
        "status": "ready",
        "database": "connected",
    }

