"""SQLAlchemy 2.x schema definitions and initialization for RAMPART Chronicle.

Supports PostgreSQL in production and SQLite for local development and testing.
Defines composite indexes for timeline queries and uniqueness constraints for
tamper-evident hash chaining.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import (
    DateTime,
    Engine,
    Index,
    Integer,
    JSON,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base class for Chronicle database models."""


class ChronicleEventRecord(Base):
    """Persistent database model for a Chronicle event."""

    __tablename__ = "chronicle_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    event_id: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False, index=True
    )
    stream_key: Mapped[str] = mapped_column(
        String(256), nullable=False, index=True
    )
    stream_sequence: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    event_type: Mapped[str] = mapped_column(
        String(64), nullable=False, index=True
    )
    schema_version: Mapped[str] = mapped_column(
        String(16), nullable=False, default="1.0.0"
    )

    event_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    recorded_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )

    environment: Mapped[str] = mapped_column(
        String(64), nullable=False, index=True
    )
    feature_name: Mapped[str] = mapped_column(
        String(128), nullable=False, index=True
    )
    experiment_id: Mapped[str | None] = mapped_column(
        String(128), nullable=True, index=True
    )
    rollout_id: Mapped[str | None] = mapped_column(
        String(128), nullable=True, index=True
    )
    incident_id: Mapped[str | None] = mapped_column(
        String(128), nullable=True, index=True
    )
    correlation_id: Mapped[str] = mapped_column(
        String(128), nullable=False, index=True
    )

    source_component: Mapped[str] = mapped_column(
        String(64), nullable=False
    )
    evidence_kind: Mapped[str] = mapped_column(
        String(32), nullable=False, index=True
    )

    payload: Mapped[dict[str, Any]] = mapped_column(
        JSON, nullable=False
    )
    payload_hash: Mapped[str] = mapped_column(
        String(64), nullable=False
    )
    previous_event_hash: Mapped[str | None] = mapped_column(
        String(64), nullable=True
    )
    event_hash: Mapped[str] = mapped_column(
        String(64), nullable=False, index=True
    )

    __table_args__ = (
        UniqueConstraint("stream_key", "stream_sequence", name="uq_stream_key_seq"),
        Index("ix_chronicle_env_feat_time", "environment", "feature_name", "event_timestamp"),
        Index("ix_chronicle_incident_time", "incident_id", "event_timestamp"),
        Index("ix_chronicle_corr_time", "correlation_id", "event_timestamp"),
    )


def init_db(engine: Engine) -> None:
    """Initialize the Chronicle database schema.

    Parameters
    ----------
    engine:
        SQLAlchemy Engine (PostgreSQL or SQLite).
    """
    Base.metadata.create_all(bind=engine)

