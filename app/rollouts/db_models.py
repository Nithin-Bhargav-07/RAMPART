"""SQLAlchemy models for operational rollouts and Guard state persistence."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class RolloutRecord(Base):
    """Persisted operational rollout configuration and evaluation lifecycle."""

    __tablename__ = "rollouts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    rollout_id: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False, index=True
    )
    feature_name: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    environment: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    experiment_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)

    snapshot_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="DRAFT", index=True
    )  # DRAFT, GATE_EVALUATED, ACTIVE, PAUSED, COMPLETED

    is_experiment: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    rollout_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="BOOLEAN_TOGGLE"
    )  # BOOLEAN_TOGGLE, CANARY, MULTIVARIATE

    control_variant: Mapped[str] = mapped_column(
        String(64), nullable=False, default="control"
    )
    treatment_variants: Mapped[List[str]] = mapped_column(JSON, nullable=False)
    variant_allocations: Mapped[List[Dict[str, Any]]] = mapped_column(
        JSON, nullable=False
    )
    guard_policy: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    required_metrics: Mapped[List[str]] = mapped_column(JSON, nullable=False)
    minimum_traffic_per_window: Mapped[int] = mapped_column(
        Integer, nullable=False, default=100
    )

    config_version: Mapped[str] = mapped_column(
        String(64), nullable=False, default="1.0.0"
    )
    config_fingerprint: Mapped[str] = mapped_column(
        String(64), nullable=False, default=""
    )

    # Gate pre-rollout validation results
    last_gate_status: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    last_gate_assessment: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON, nullable=True
    )

    # Guard operational assessment results
    last_guard_status: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    last_guard_recommendation: Mapped[Optional[str]] = mapped_column(
        String(32), nullable=True
    )
    last_guard_assessment: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON, nullable=True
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

    # Relationships
    investigations = relationship(
        "InvestigationRecord",
        back_populates="rollout",
        order_by="InvestigationRecord.created_at.desc()",
    )
    lifecycle_transitions = relationship(
        "RolloutLifecycleTransitionRecord",
        back_populates="rollout",
        order_by="RolloutLifecycleTransitionRecord.created_at.asc()",
    )


class RolloutLifecycleTransitionRecord(Base):
    """Audit log of explicit rollout lifecycle state transitions."""

    __tablename__ = "rollout_lifecycle_transitions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    rollout_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("rollouts.rollout_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    from_state: Mapped[str] = mapped_column(String(32), nullable=False)
    to_state: Mapped[str] = mapped_column(String(32), nullable=False)
    actor_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("admin_users.id", ondelete="SET NULL"),
        nullable=True,
    )
    actor_username: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    reason: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    # Relationships
    rollout = relationship("RolloutRecord", back_populates="lifecycle_transitions")
    actor = relationship("AdminUser", foreign_keys=[actor_id])


class GuardStateRecord(Base):
    """Persisted Guard evaluation state preserving breach counters and hysteresis."""

    __tablename__ = "guard_states"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    rollout_id: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False, index=True
    )
    feature_name: Mapped[str] = mapped_column(String(128), nullable=False)
    experiment_id: Mapped[str] = mapped_column(String(128), nullable=False)

    current_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="INSUFFICIENT_EVIDENCE"
    )
    consecutive_breaches: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    consecutive_recoveries: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )

    last_window_key: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    last_evaluated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_recommendation: Mapped[Optional[str]] = mapped_column(
        String(32), nullable=True
    )
    last_recommendation_time: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    state_payload: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

