"""SQLAlchemy database models for Prometheus integration."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional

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


class PrometheusIntegration(Base):
    """Prometheus telemetry server connection configuration and health status.

    Enforces singleton pattern at schema level: RAMPART connects to a single
    primary Prometheus instance.
    """

    __tablename__ = "prometheus_integrations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    singleton_lock: Mapped[int] = mapped_column(
        Integer, unique=True, nullable=False, default=1
    )

    api_url: Mapped[str] = mapped_column(String(512), nullable=False)
    auth_type: Mapped[str] = mapped_column(String(32), nullable=False, default="NONE")
    encrypted_credentials: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    verify_tls: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    status: Mapped[str] = mapped_column(String(32), nullable=False, default="CONNECTED")

    # JSON configuration for metric and label mappings
    metric_mappings: Mapped[Dict[str, Any]] = mapped_column(
        JSON, nullable=False, default=dict
    )

    # Health and connectivity timestamps
    last_connection_test_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_connection_test_success: Mapped[Optional[bool]] = mapped_column(
        Boolean, nullable=True
    )
    last_connection_test_error: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True
    )
    last_successful_connection_at: Mapped[Optional[datetime]] = mapped_column(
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
        CheckConstraint("singleton_lock = 1", name="ck_prometheus_singleton"),
    )

