"""Safety guardrails preventing Demo Mode from touching live integrations or production state."""

from __future__ import annotations

from fastapi import Depends, HTTPException, status

from app.config import Settings, get_settings
from app.demo.state import is_demo_mode_active


def ensure_not_demo_mode(
    action: str = "external integration or production action",
    settings: Settings | None = None,
) -> None:
    """Raise HTTP 403 if Demo Mode is currently active."""
    if is_demo_mode_active(settings):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                f"Operation blocked in Demo Mode: {action}. "
                "Exit Demo Mode to interact with live Flagsmith, Prometheus, or operational records."
            ),
        )


def require_non_demo_mode(settings: Settings = Depends(get_settings)) -> None:
    """FastAPI dependency blocking live external/mutating operations in Demo Mode."""
    ensure_not_demo_mode(
        "live external integrations and production actions are disabled",
        settings=settings,
    )
