"""FastAPI dependencies for authentication, session verification, and CSRF protection."""

from __future__ import annotations

import secrets

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.auth.models import AdminSession, AdminUser
from app.auth.security import get_active_session
from app.config import Settings, get_settings
from app.database import get_db


def get_current_session(
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AdminSession:
    """Extract and validate the active server-side session from cookie."""
    session_id = request.cookies.get(settings.SESSION_COOKIE_NAME)
    if not session_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    admin_session = get_active_session(db, session_id)
    if admin_session is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session",
        )

    return admin_session


def get_current_admin(
    session: AdminSession = Depends(get_current_session),
) -> AdminUser:
    """Retrieve the authenticated administrator associated with the active session."""
    return session.user


def verify_csrf(
    request: Request,
    session: AdminSession = Depends(get_current_session),
    settings: Settings = Depends(get_settings),
) -> None:
    """Validate CSRF token header for cookie-authenticated state-changing requests."""
    # State-changing HTTP methods require CSRF validation
    if request.method in ("POST", "PUT", "DELETE", "PATCH"):
        csrf_header = request.headers.get(settings.CSRF_HEADER_NAME)
        if not csrf_header or not secrets.compare_digest(csrf_header, session.csrf_token):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid or missing CSRF token",
            )

