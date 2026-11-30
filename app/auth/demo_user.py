"""Idempotent provisioning for the dedicated least-privileged public demo account.

Safety guarantees:
- Reads credentials exclusively from settings / environment variables
  (DEMO_USER_USERNAME, DEMO_USER_PASSWORD).
- Never hardcodes passwords or default credentials.
- Never logs passwords or password hashes.
- Always provisions against the operational authentication database.
- Idempotent: creates the DEMO user only if absent; NEVER resets passwords
  or modifies existing ADMIN/OPERATOR/DEVELOPER/DEMO accounts on startup.
- Explicit password rotation is supported only via manual CLI `--rotate-password`.
"""

from __future__ import annotations

import logging
from typing import Callable

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.auth.models import AdminUser, UserRole
from app.auth.security import hash_password, revoke_user_sessions
from app.config import Settings
from app.database import SessionLocal

logger = logging.getLogger("rampart.auth.demo_user")


def bootstrap_demo_user(
    db: Session,
    *,
    username: str,
    password: str,
    full_name: str | None = None,
    rotate_password: bool = False,
) -> str:
    """Create the dedicated DEMO account if absent, or rotate password if explicitly requested.

    Returns one of: 'created', 'unchanged', 'rotated', 'skipped_conflict'.
    """
    clean_username = username.strip()
    if not clean_username or not password:
        raise ValueError("DEMO_USER_USERNAME and DEMO_USER_PASSWORD must be non-empty.")

    existing = db.execute(
        select(AdminUser).where(func.lower(AdminUser.username) == clean_username.lower())
    ).scalar_one_or_none()

    if existing is not None:
        if existing.role != UserRole.DEMO.value:
            # Never overwrite or downgrade an existing ADMIN, OPERATOR, or DEVELOPER account.
            logger.warning(
                "Skipping demo user provisioning: username '%s' already belongs to a non-DEMO account.",
                clean_username,
            )
            return "skipped_conflict"

        if not rotate_password:
            return "unchanged"

        existing.password_hash = hash_password(password)
        existing.is_active = True
        revoke_user_sessions(db, existing.id)
        db.commit()
        return "rotated"

    if rotate_password:
        raise LookupError(
            f"Cannot rotate password: demo user '{clean_username}' does not exist."
        )

    user = AdminUser(
        username=clean_username,
        email=None,
        password_hash=hash_password(password),
        role=UserRole.DEMO.value,
        is_active=True,
        full_name=full_name.strip() if full_name else "RAMPART Hackathon Judge Demo",
    )
    db.add(user)
    db.commit()
    return "created"


def ensure_demo_user_provisioned(
    settings: Settings,
    *,
    session_factory: Callable[[], Session] = SessionLocal,
) -> str:
    """Safely provision the dedicated demo user if env vars are configured.

    Returns one of: 'created', 'unchanged', 'skipped_unconfigured', 'skipped_conflict', 'skipped_db_unavailable'.
    """
    username = (settings.DEMO_USER_USERNAME or "").strip()
    password = settings.DEMO_USER_PASSWORD or ""

    if not username or not password:
        return "skipped_unconfigured"

    try:
        with session_factory() as db:
            outcome = bootstrap_demo_user(
                db,
                username=username,
                password=password,
            )
        if outcome == "created":
            logger.info("Provisioned dedicated DEMO account (username=%s).", username)
        elif outcome == "unchanged":
            logger.info("Dedicated DEMO account already exists (username=%s).", username)
        return outcome
    except SQLAlchemyError as exc:
        logger.warning(
            "Skipping demo user provisioning during startup (%s).",
            type(exc).__name__,
        )
        return "skipped_db_unavailable"
