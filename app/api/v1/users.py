"""User management API router (Admin only) for RAMPART RBAC."""

from __future__ import annotations

import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.dependencies import require_admin, verify_csrf
from app.auth.models import AdminUser, UserRole
from app.auth.schemas import CreateUserRequest, UpdateUserRequest, UserResponse
from app.auth.security import hash_password, revoke_user_sessions
from app.database import get_db

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/users", tags=["User Management"])


@router.get(
    "/",
    response_model=List[UserResponse],
    summary="List all users (Admin only)",
)
def list_users(
    role: Optional[str] = Query(None, description="Filter by role: ADMIN, OPERATOR, DEVELOPER"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    db: Session = Depends(get_db),
    _current_admin: AdminUser = Depends(require_admin),
) -> List[UserResponse]:
    """Retrieve all user accounts matching optional filters."""
    stmt = select(AdminUser)
    if role:
        stmt = stmt.where(AdminUser.role == role.upper())
    if is_active is not None:
        stmt = stmt.where(AdminUser.is_active.is_(is_active))

    stmt = stmt.order_by(AdminUser.created_at.asc())
    records = db.execute(stmt).scalars().all()
    return [UserResponse.model_validate(r) for r in records]


@router.post(
    "/",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new user account (Admin only)",
    dependencies=[Depends(verify_csrf)],
)
def create_user(
    payload: CreateUserRequest,
    db: Session = Depends(get_db),
    _current_admin: AdminUser = Depends(require_admin),
) -> UserResponse:
    """Create a new user account with assigned role (Admin only)."""
    # Check for duplicate username
    existing = db.execute(
        select(AdminUser.id).where(
            func.lower(AdminUser.username) == payload.username.lower()
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"User '{payload.username}' already exists.",
        )

    # Check for duplicate email if provided
    clean_email = payload.email.strip().lower() if payload.email else None
    if clean_email:
        existing_email = db.execute(
            select(AdminUser.id).where(
                func.lower(AdminUser.email) == clean_email
            )
        ).scalar_one_or_none()
        if existing_email is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Email '{payload.email}' is already registered.",
            )

    try:
        new_user = AdminUser(
            username=payload.username,
            email=clean_email,
            password_hash=hash_password(payload.password),
            role=payload.role.value,
            full_name=payload.full_name,
            is_active=payload.is_active,
        )
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        return UserResponse.model_validate(new_user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"User '{payload.username}' already exists.",
        ) from None


@router.get(
    "/{user_id}",
    response_model=UserResponse,
    summary="Retrieve user details by ID (Admin only)",
)
def get_user_by_id(
    user_id: int,
    db: Session = Depends(get_db),
    _current_admin: AdminUser = Depends(require_admin),
) -> UserResponse:
    """Retrieve details for a specific user account."""
    user = db.execute(
        select(AdminUser).where(AdminUser.id == user_id)
    ).scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} not found.",
        )
    return UserResponse.model_validate(user)


@router.patch(
    "/{user_id}",
    response_model=UserResponse,
    summary="Update user role, status, or credentials (Admin only)",
    dependencies=[Depends(verify_csrf)],
)
def update_user(
    user_id: int,
    payload: UpdateUserRequest,
    db: Session = Depends(get_db),
    _current_admin: AdminUser = Depends(require_admin),
) -> UserResponse:
    """Update role, active state, full name, or reset password for a user.

    Enforces that the last active administrator cannot be demoted or deactivated.
    """
    user = db.execute(
        select(AdminUser).where(AdminUser.id == user_id)
    ).scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} not found.",
        )

    # Protect against demoting or deactivating the last active administrator
    is_demoting = (
        payload.role is not None
        and user.role == UserRole.ADMIN.value
        and payload.role.value != UserRole.ADMIN.value
    )
    is_deactivating = (
        payload.is_active is False
        and user.role == UserRole.ADMIN.value
        and user.is_active is True
    )

    if is_demoting or is_deactivating:
        active_admin_count = db.execute(
            select(func.count(AdminUser.id)).where(
                AdminUser.role == UserRole.ADMIN.value,
                AdminUser.is_active.is_(True),
            )
        ).scalar() or 0

        if active_admin_count <= 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot demote or deactivate the last active administrator.",
            )

    sessions_revoked = False

    if payload.email is not None:
        clean_email = payload.email.strip().lower() if payload.email.strip() else None
        if clean_email:
            existing_email = db.execute(
                select(AdminUser.id).where(
                    func.lower(AdminUser.email) == clean_email,
                    AdminUser.id != user_id,
                )
            ).scalar_one_or_none()
            if existing_email is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Email '{payload.email}' is already registered to another user.",
                )
        user.email = clean_email

    if payload.role is not None:
        user.role = payload.role.value

    if payload.is_active is not None:
        user.is_active = payload.is_active
        if not payload.is_active:
            # Deactivating a user immediately revokes all their active sessions
            revoke_user_sessions(db, user.id)
            sessions_revoked = True

    if payload.full_name is not None:
        user.full_name = payload.full_name

    if payload.password is not None:
        user.password_hash = hash_password(payload.password)
        if not sessions_revoked:
            revoke_user_sessions(db, user.id)

    db.commit()
    db.refresh(user)
    return UserResponse.model_validate(user)

