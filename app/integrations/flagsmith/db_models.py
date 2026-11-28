"""SQLAlchemy models for Flagsmith integration configuration and stored snapshots."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, List, Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class FlagsmithIntegration(Base):
    """Flagsmith integration connection configuration and status.

    Enforces singleton pattern at database schema level: RAMPART connects to
    a single Flagsmith organization/instance at any given time.
    """

    __tablename__ = "flagsmith_integrations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Database-level singleton lock: must be 1 and unique
    singleton_lock: Mapped[int] = mapped_column(
        Integer, unique=True, nullable=False, default=1
    )

    api_url: Mapped[str] = mapped_column(String(512), nullable=False)
    encrypted_master_api_key: Mapped[str] = mapped_column(Text, nullable=False)
    master_api_key_last_four: Mapped[str] = mapped_column(String(8), nullable=False)

    status: Mapped[str] = mapped_column(String(32), nullable=False, default="CONNECTED")

    # Selected Project & Environment
    selected_project_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    selected_project_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    selected_environment_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    selected_environment_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    selected_environment_api_key: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Connection health & testing timestamps
    last_connection_test_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_connection_test_success: Mapped[bool | None] = mapped_column(
        Boolean, nullable=True
    )
    last_connection_test_error: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )
    last_successful_connection_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_snapshot_retrieval_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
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

    __table_args__ = (
        CheckConstraint("singleton_lock = 1", name="ck_flagsmith_singleton"),
    )


class FlagsmithSnapshotRecord(Base):
    """Persisted normalised Flagsmith configuration snapshot.

    Guarantees:
    - Never stores raw credentials or raw API payloads.
    - Preserves exact configuration fingerprint, completeness rating, and issue log.
    - Explicitly tags whether the snapshot is trusted for Gate pre-rollout evaluation.
    - Immutable historical record: snapshots are append-only.
    """

    __tablename__ = "flagsmith_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    snapshot_id: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False, index=True
    )

    project_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    project_name: Mapped[str] = mapped_column(String(128), nullable=False)
    environment_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    environment_name: Mapped[str] = mapped_column(String(128), nullable=False)

    fingerprint: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    completeness: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    is_trusted: Mapped[bool] = mapped_column(Boolean, nullable=False, index=True)
    provenance: Mapped[str] = mapped_column(
        String(32), nullable=False, default="SYNTHETIC_FIXTURE", index=True
    )
    integration_id: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, index=True
    )

    features_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    feature_states_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    segments_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    feature_segments_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    issues: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    normalized_snapshot: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)

    retrieved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )

