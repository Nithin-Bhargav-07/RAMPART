"""Initial database schema for RAMPART.

Revision ID: 0001
Revises:
Create Date: 2026-11-09 21:30:00.000000

Creates:
- chronicle_events: append-only evidence store and audit event log
- admin_users: administrator account credentials
- admin_sessions: server-side sessions with CSRF tokens
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── 1. Create chronicle_events table ──────────────────────────────────────
    op.create_table(
        "chronicle_events",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("event_id", sa.String(length=64), nullable=False),
        sa.Column("stream_key", sa.String(length=256), nullable=False),
        sa.Column("stream_sequence", sa.Integer(), nullable=False),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("schema_version", sa.String(length=16), server_default="1.0.0", nullable=False),
        sa.Column("event_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("recorded_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("environment", sa.String(length=64), nullable=False),
        sa.Column("feature_name", sa.String(length=128), nullable=False),
        sa.Column("experiment_id", sa.String(length=128), nullable=True),
        sa.Column("rollout_id", sa.String(length=128), nullable=True),
        sa.Column("incident_id", sa.String(length=128), nullable=True),
        sa.Column("correlation_id", sa.String(length=128), nullable=False),
        sa.Column("source_component", sa.String(length=64), nullable=False),
        sa.Column("evidence_kind", sa.String(length=32), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("payload_hash", sa.String(length=64), nullable=False),
        sa.Column("previous_event_hash", sa.String(length=64), nullable=True),
        sa.Column("event_hash", sa.String(length=64), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("stream_key", "stream_sequence", name="uq_stream_key_seq"),
    )
    op.create_index("ix_chronicle_events_event_id", "chronicle_events", ["event_id"], unique=True)
    op.create_index("ix_chronicle_events_stream_key", "chronicle_events", ["stream_key"], unique=False)
    op.create_index("ix_chronicle_events_event_type", "chronicle_events", ["event_type"], unique=False)
    op.create_index("ix_chronicle_events_event_timestamp", "chronicle_events", ["event_timestamp"], unique=False)
    op.create_index("ix_chronicle_events_recorded_timestamp", "chronicle_events", ["recorded_timestamp"], unique=False)
    op.create_index("ix_chronicle_events_environment", "chronicle_events", ["environment"], unique=False)
    op.create_index("ix_chronicle_events_feature_name", "chronicle_events", ["feature_name"], unique=False)
    op.create_index("ix_chronicle_events_experiment_id", "chronicle_events", ["experiment_id"], unique=False)
    op.create_index("ix_chronicle_events_rollout_id", "chronicle_events", ["rollout_id"], unique=False)
    op.create_index("ix_chronicle_events_incident_id", "chronicle_events", ["incident_id"], unique=False)
    op.create_index("ix_chronicle_events_correlation_id", "chronicle_events", ["correlation_id"], unique=False)
    op.create_index("ix_chronicle_events_evidence_kind", "chronicle_events", ["evidence_kind"], unique=False)
    op.create_index("ix_chronicle_events_event_hash", "chronicle_events", ["event_hash"], unique=False)
    op.create_index(
        "ix_chronicle_env_feat_time",
        "chronicle_events",
        ["environment", "feature_name", "event_timestamp"],
        unique=False,
    )
    op.create_index(
        "ix_chronicle_incident_time",
        "chronicle_events",
        ["incident_id", "event_timestamp"],
        unique=False,
    )
    op.create_index(
        "ix_chronicle_corr_time",
        "chronicle_events",
        ["correlation_id", "event_timestamp"],
        unique=False,
    )

    # ── 2. Create admin_users table ───────────────────────────────────────────
    op.create_table(
        "admin_users",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("username", sa.String(length=64), nullable=False),
        sa.Column("password_hash", sa.String(length=256), nullable=False),
        sa.Column("singleton_lock", sa.Integer(), server_default="1", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("singleton_lock", name="uq_admin_singleton_lock"),
        sa.CheckConstraint("singleton_lock = 1", name="ck_admin_singleton"),
    )
    op.create_index("ix_admin_users_username", "admin_users", ["username"], unique=True)

    # ── 3. Create admin_sessions table ────────────────────────────────────────
    op.create_table(
        "admin_sessions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("session_token_hash", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("csrf_token", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_revoked", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["admin_users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_admin_sessions_session_token_hash", "admin_sessions", ["session_token_hash"], unique=True)
    op.create_index("ix_admin_sessions_user_id", "admin_sessions", ["user_id"], unique=False)
    op.create_index("ix_admin_sessions_expires_at", "admin_sessions", ["expires_at"], unique=False)
    op.create_index("ix_admin_sessions_is_revoked", "admin_sessions", ["is_revoked"], unique=False)


def downgrade() -> None:
    op.drop_table("admin_sessions")
    op.drop_table("admin_users")
    op.drop_table("chronicle_events")

