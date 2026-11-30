"""FastAPI dependencies for multi-user authentication, RBAC authorization, and CSRF protection."""

from __future__ import annotations

import secrets
from typing import Callable

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.auth.models import AdminSession, AdminUser, UserRole
from app.auth.security import get_active_session
from app.config import Settings, get_settings
from app.database import get_operational_db


def get_current_session(
    request: Request,
    db: Session = Depends(get_operational_db),
    settings: Settings = Depends(get_settings),
) -> AdminSession:
    """Extract and validate the active server-side session from cookie.

    Rejects requests if the session token is missing, expired, revoked, or belongs
    to a deactivated user account.
    """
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

    # Inactive users cannot authenticate
    if not admin_session.user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is deactivated",
        )

    return admin_session


def get_current_user(
    session: AdminSession = Depends(get_current_session),
) -> AdminUser:
    """Retrieve the authenticated user associated with the active session."""
    return session.user


def get_current_admin(
    session: AdminSession = Depends(get_current_session),
) -> AdminUser:
    """Retrieve the authenticated administrator; requires ADMIN role."""
    user = session.user
    if user.role != UserRole.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator access required",
        )
    return user


def require_roles(*allowed_roles: UserRole | str) -> Callable[[AdminSession], AdminUser]:
    """Reusable RBAC dependency enforcing that the user holds one of the allowed roles.

    Enforced strictly on the backend.
    """
    role_values = {
        r.value if isinstance(r, UserRole) else str(r) for r in allowed_roles
    }

    def role_checker(session: AdminSession = Depends(get_current_session)) -> AdminUser:
        user = session.user
        if user.role not in role_values:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Forbidden: Action requires one of roles: {', '.join(sorted(role_values))}",
            )
        return user

    return role_checker


# Canonical role dependency shortcuts
require_admin = require_roles(UserRole.ADMIN)
require_operator = require_roles(UserRole.ADMIN, UserRole.OPERATOR)
require_developer = require_roles(UserRole.ADMIN, UserRole.OPERATOR, UserRole.DEVELOPER)
require_demo_manager = require_roles(UserRole.ADMIN, UserRole.OPERATOR, UserRole.DEMO)
require_viewer = require_roles(
    UserRole.ADMIN,
    UserRole.OPERATOR,
    UserRole.DEVELOPER,
    UserRole.DEMO,
)


def verify_csrf(
    request: Request,
    session: AdminSession = Depends(get_current_session),
    settings: Settings = Depends(get_settings),
) -> None:
    """Validate CSRF token header for cookie-authenticated state-changing requests."""
    if request.method in ("POST", "PUT", "DELETE", "PATCH"):
        csrf_header = request.headers.get(settings.CSRF_HEADER_NAME)
        if not csrf_header or not secrets.compare_digest(csrf_header, session.csrf_token):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid or missing CSRF token",
            )
