"""SQLAlchemy models for persistent investigations and timestamped investigation notes."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class InvestigationRecord(Base):
    """Relational investigation record linked to a rollout and a stable finding identity."""

    __tablename__ = "investigations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    investigation_id: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False, index=True
    )
    rollout_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("rollouts.rollout_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    finding_key: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    severity: Mapped[str] = mapped_column(
        String(32), nullable=False, default="AT_RISK"
    )  # INFO, WARNING, AT_RISK, CRITICAL
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="OPEN", index=True
    )  # OPEN, ACKNOWLEDGED, INVESTIGATING, RESOLVED, DISMISSED

    assignee_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("admin_users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    created_by_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("admin_users.id", ondelete="SET NULL"),
        nullable=True,
    )

    resolution_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    dismissal_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    occurrence_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    evaluation_history: Mapped[List[Dict[str, Any]]] = mapped_column(
        JSON, nullable=False, default=list
    )

    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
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
    resolved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    dismissed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    rollout = relationship("RolloutRecord", back_populates="investigations")
    assignee = relationship("AdminUser", foreign_keys=[assignee_id])
    created_by = relationship("AdminUser", foreign_keys=[created_by_id])
    notes = relationship(
        "InvestigationNoteRecord",
        back_populates="investigation",
        order_by="InvestigationNoteRecord.created_at.asc()",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        Index(
            "uq_active_investigation_per_finding",
            "rollout_id",
            "finding_key",
            unique=True,
            postgresql_where=text("status NOT IN ('RESOLVED', 'DISMISSED')"),
            sqlite_where=text("status NOT IN ('RESOLVED', 'DISMISSED')"),
        ),
    )


class InvestigationNoteRecord(Base):
    """Append-only timestamped notes created on an investigation."""

    __tablename__ = "investigation_notes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    note_id: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False, index=True
    )
    investigation_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("investigations.investigation_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    author_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("admin_users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    # Relationships
    investigation = relationship("InvestigationRecord", back_populates="notes")
    author = relationship("AdminUser", foreign_keys=[author_id])

