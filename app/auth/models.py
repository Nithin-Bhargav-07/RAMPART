"""SQLAlchemy models for administrator authentication and server-side sessions."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class AdminUser(Base):
    """Administrator account model.

    RAMPART is initially a single-administrator self-hosted application.
    Enforces a strict singleton invariant at the database schema level:
    at most one administrator row can ever exist in this table.
    """

    __tablename__ = "admin_users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False, index=True
    )
    password_hash: Mapped[str] = mapped_column(String(256), nullable=False)

    # Database-level singleton lock: must be 1 and unique
    singleton_lock: Mapped[int] = mapped_column(
        Integer, unique=True, nullable=False, default=1
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
    last_login_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    sessions: Mapped[List[AdminSession]] = relationship(
        "AdminSession", back_populates="user", cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint("singleton_lock = 1", name="ck_admin_singleton"),
    )


class AdminSession(Base):
    """Server-side session model backing cookie authentication and CSRF protection.

    Raw session tokens are NEVER stored in the database; only SHA-256 hashes
    are persisted.
    """

    __tablename__ = "admin_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_token_hash: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False, index=True
    )
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("admin_users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    csrf_token: Mapped[str] = mapped_column(String(64), nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    is_revoked: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False, index=True
    )

    user: Mapped[AdminUser] = relationship("AdminUser", back_populates="sessions")

