"""Security utilities: password hashing with bcrypt, token generation, and session lifecycle.

Guarantees:
- Raw session tokens are never stored in the database; only SHA-256 hashes are persisted.
- Cryptographically secure tokens for sessions and CSRF tokens.
- Safe password hashing using bcrypt with 12 rounds.
- Full session invalidation on password rotation or logout.
"""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

import bcrypt
import argon2
from argon2.exceptions import Argon2Error, InvalidHash, VerificationError, VerifyMismatchError
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.auth.models import AdminSession, AdminUser

_hasher = argon2.PasswordHasher()


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _hasher.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify plaintext password against Argon2id or legacy bcrypt hash."""
    if not plain_password or not hashed_password:
        return False
    if hashed_password.startswith("$argon2"):
        try:
            return _hasher.verify(hashed_password, plain_password)
        except (VerifyMismatchError, VerificationError, InvalidHash, Argon2Error):
            return False
        except Exception:
            return False
    if hashed_password.startswith(("$2a$", "$2b$", "$2y$")):
        try:
            return bcrypt.checkpw(
                plain_password.encode("utf-8"),
                hashed_password.encode("utf-8"),
            )
        except Exception:
            return False
    # Fallback attempt
    try:
        return _hasher.verify(hashed_password, plain_password)
    except Exception:
        pass
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8"),
        )
    except Exception:
        return False


def generate_secure_token() -> str:
    """Generate a cryptographically secure URL-safe token (32 bytes entropy)."""
    return secrets.token_urlsafe(32)


def hash_session_token(token: str) -> str:
    """Compute SHA-256 hex digest of a raw session token for database storage."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(
    db: Session,
    user: AdminUser,
    max_age_seconds: int = 86400,
) -> tuple[AdminSession, str]:
    """Create and persist a new server-side session for an administrator.

    Returns
    -------
    tuple[AdminSession, str]
        The database session model and the raw session token (for cookie transmission).
        Only the SHA-256 hash of the token is stored in the database.
    """
    raw_token = generate_secure_token()
    token_hash = hash_session_token(raw_token)
    csrf_token = generate_secure_token()
    now = datetime.now(timezone.utc)

    session = AdminSession(
        session_token_hash=token_hash,
        user_id=user.id,
        csrf_token=csrf_token,
        created_at=now,
        expires_at=now + timedelta(seconds=max_age_seconds),
        is_revoked=False,
    )
    db.add(session)
    user.last_login_at = now
    db.commit()
    db.refresh(session)
    return session, raw_token


def get_active_session(db: Session, raw_token: str) -> AdminSession | None:
    """Retrieve an active, non-expired, non-revoked session by raw token.

    Hashes the incoming raw token and looks up the stored hash in the database.
    Also validates expiration against UTC time and revokes expired sessions.
    """
    if not raw_token:
        return None

    token_hash = hash_session_token(raw_token)
    now = datetime.now(timezone.utc)
    stmt = (
        select(AdminSession)
        .where(
            AdminSession.session_token_hash == token_hash,
            AdminSession.is_revoked.is_(False),
        )
    )
    session = db.execute(stmt).scalar_one_or_none()
    if session is None:
        return None

    # Check expiration and mark revoked if expired
    exp = session.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp <= now:
        session.is_revoked = True
        db.commit()
        return None

    return session


def revoke_session(db: Session, session: AdminSession) -> None:
    """Mark a session as revoked."""
    session.is_revoked = True
    db.commit()


def revoke_user_sessions(db: Session, user_id: int) -> int:
    """Revoke ALL active sessions for a given user (e.g. on deactivation or admin reset)."""
    stmt = (
        update(AdminSession)
        .where(
            AdminSession.user_id == user_id,
            AdminSession.is_revoked.is_(False),
        )
        .values(is_revoked=True)
    )
    result = db.execute(stmt)
    db.commit()
    return result.rowcount


def revoke_other_sessions(db: Session, user_id: int, current_session_id: int) -> int:
    """Revoke all active sessions for a user other than the current session.

    Returns the number of sessions revoked.
    """
    stmt = (
        update(AdminSession)
        .where(
            AdminSession.user_id == user_id,
            AdminSession.id != current_session_id,
            AdminSession.is_revoked.is_(False),
        )
        .values(is_revoked=True)
    )
    result = db.execute(stmt)
    db.commit()
    return result.rowcount
