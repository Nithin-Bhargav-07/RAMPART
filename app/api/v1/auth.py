"""Authentication API router for RAMPART multi-user authentication and session management."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_session, verify_csrf
from app.auth.models import AdminSession, AdminUser, UserRole
from app.auth.schemas import (
    AdminLoginRequest,
    AdminSetupRequest,
    AuthStatusResponse,
    MessageResponse,
    PasswordChangeRequest,
    SetupStatusResponse,
    UserRegisterRequest,
    UserResponse,
)
from app.auth.security import (
    create_session,
    hash_password,
    revoke_other_sessions,
    revoke_session,
    verify_password,
)
from app.config import Settings, get_settings
from app.database import get_operational_db

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.get("/setup-status", response_model=SetupStatusResponse)
def get_setup_status(db: Session = Depends(get_operational_db)) -> SetupStatusResponse:
    """Check whether initial one-time administrator account creation is required."""
    existing_admin = db.execute(
        select(AdminUser.id).where(AdminUser.role == UserRole.ADMIN.value)
    ).scalar_one_or_none()
    return SetupStatusResponse(setup_required=existing_admin is None)


@router.post(
    "/setup",
    response_model=AuthStatusResponse,
    status_code=status.HTTP_201_CREATED,
)
def initial_admin_setup(
    payload: AdminSetupRequest,
    response: Response,
    db: Session = Depends(get_operational_db),
    settings: Settings = Depends(get_settings),
) -> AuthStatusResponse:
    """Create the primary administrator account (one-time setup only)."""
    # 1. Enforce initial setup lock if any administrator already exists
    existing_admin = db.execute(
        select(AdminUser.id).where(AdminUser.role == UserRole.ADMIN.value)
    ).scalar_one_or_none()
    if existing_admin is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Administrator already configured. Registration is disabled.",
        )

    # 2. Check if email is already taken if provided
    if payload.email:
        existing_email = db.execute(
            select(AdminUser.id).where(
                func.lower(AdminUser.email) == payload.email.lower()
            )
        ).scalar_one_or_none()
        if existing_email is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email address is already registered.",
            )

    # 3. Create the initial administrator account
    try:
        user = AdminUser(
            username=payload.username.strip(),
            email=payload.email.strip().lower() if payload.email else None,
            password_hash=hash_password(payload.password),
            role=UserRole.ADMIN.value,
            is_active=True,
            full_name=payload.full_name.strip() if payload.full_name else None,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Administrator already configured or username/email conflict.",
        ) from None

    # 4. Establish initial authenticated session
    session, raw_token = create_session(db, user, max_age_seconds=settings.SESSION_MAX_AGE_SECONDS)

    response.set_cookie(
        key=settings.SESSION_COOKIE_NAME,
        value=raw_token,
        max_age=settings.SESSION_MAX_AGE_SECONDS,
        httponly=settings.COOKIE_HTTPONLY,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        path="/",
    )

    return AuthStatusResponse(
        authenticated=True,
        user=UserResponse.model_validate(user),
        csrf_token=session.csrf_token,
    )


@router.post(
    "/register",
    response_model=AuthStatusResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Self-registration for new users",
)
def register(
    payload: UserRegisterRequest,
    response: Response,
    db: Session = Depends(get_operational_db),
    settings: Settings = Depends(get_settings),
) -> AuthStatusResponse:
    """Register a new user account with default DEVELOPER role."""
    if not settings.is_public_registration_enabled:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Public registration is disabled. Contact an administrator.",
        )
    clean_username = payload.username.strip()
    clean_email = payload.email.strip().lower()
    clean_full_name = payload.full_name.strip()

    # 1. Enforce unique username
    existing_username = db.execute(
        select(AdminUser.id).where(
            func.lower(AdminUser.username) == clean_username.lower()
        )
    ).scalar_one_or_none()
    if existing_username is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username is already registered.",
        )

    # 2. Enforce unique email
    existing_email = db.execute(
        select(AdminUser.id).where(
            func.lower(AdminUser.email) == clean_email
        )
    ).scalar_one_or_none()
    if existing_email is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email address is already registered.",
        )

    # 3. Create user with DEVELOPER role
    try:
        user = AdminUser(
            username=clean_username,
            email=clean_email,
            password_hash=hash_password(payload.password),
            role=UserRole.DEVELOPER.value,
            is_active=True,
            full_name=clean_full_name,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username or email address is already registered.",
        ) from None

    # 4. Establish authenticated session
    session, raw_token = create_session(db, user, max_age_seconds=settings.SESSION_MAX_AGE_SECONDS)

    response.set_cookie(
        key=settings.SESSION_COOKIE_NAME,
        value=raw_token,
        max_age=settings.SESSION_MAX_AGE_SECONDS,
        httponly=settings.COOKIE_HTTPONLY,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        path="/",
    )

    return AuthStatusResponse(
        authenticated=True,
        user=UserResponse.model_validate(user),
        csrf_token=session.csrf_token,
    )


@router.post("/login", response_model=AuthStatusResponse)
def login(
    payload: AdminLoginRequest,
    response: Response,
    db: Session = Depends(get_operational_db),
    settings: Settings = Depends(get_settings),
) -> AuthStatusResponse:
    """Authenticate credentials (by username or email) and establish a server-side session."""
    query = payload.username.strip()

    stmt = select(AdminUser).where(
        or_(
            func.lower(AdminUser.username) == query.lower(),
            func.lower(AdminUser.email) == query.lower(),
        )
    )
    user = db.execute(stmt).scalar_one_or_none()

    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

    # Disallow login for inactive accounts
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is deactivated",
        )

    # Issue server-side session
    session, raw_token = create_session(db, user, max_age_seconds=settings.SESSION_MAX_AGE_SECONDS)

    response.set_cookie(
        key=settings.SESSION_COOKIE_NAME,
        value=raw_token,
        max_age=settings.SESSION_MAX_AGE_SECONDS,
        httponly=settings.COOKIE_HTTPONLY,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        path="/",
    )

    return AuthStatusResponse(
        authenticated=True,
        user=UserResponse.model_validate(user),
        csrf_token=session.csrf_token,
    )


@router.post("/logout", response_model=MessageResponse)
def logout(
    response: Response,
    db: Session = Depends(get_operational_db),
    session: AdminSession = Depends(get_current_session),
    _csrf: None = Depends(verify_csrf),
    settings: Settings = Depends(get_settings),
) -> MessageResponse:
    """Revoke active session and clear authentication cookie."""
    revoke_session(db, session)
    response.delete_cookie(key=settings.SESSION_COOKIE_NAME, path="/")
    return MessageResponse(message="Successfully logged out")


@router.get("/me", response_model=AuthStatusResponse)
def get_current_user(
    session: AdminSession = Depends(get_current_session),
) -> AuthStatusResponse:
    """Retrieve currently authenticated user details."""
    return AuthStatusResponse(
        authenticated=True,
        user=UserResponse.model_validate(session.user),
        csrf_token=session.csrf_token,
    )


@router.post("/password", response_model=MessageResponse)
def change_password(
    payload: PasswordChangeRequest,
    db: Session = Depends(get_operational_db),
    session: AdminSession = Depends(get_current_session),
    _csrf: None = Depends(verify_csrf),
) -> MessageResponse:
    """Change user password (requires current password confirmation).

    Invalidates all other active sessions for this user.
    """
    user = session.user
    if user.role == UserRole.DEMO.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Shared demo account password cannot be changed via API.",
        )
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )

    user.password_hash = hash_password(payload.new_password)
    revoke_other_sessions(db, user.id, session.id)
    db.commit()

    return MessageResponse(message="Password updated successfully")
