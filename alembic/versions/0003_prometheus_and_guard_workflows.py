"""Add Prometheus integration, rollouts, and guard state tables.

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-10 11:30:00.000000

Creates:
- prometheus_integrations: singleton integration configuration and health status
- rollouts: operational rollout definitions and lifecycle tracking
- guard_states: persisted Guard evaluation state, breach counters, and hysteresis
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── 1. Create prometheus_integrations table ──────────────────────────────
    op.create_table(
        "prometheus_integrations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("singleton_lock", sa.Integer(), server_default="1", nullable=False),
        sa.Column("api_url", sa.String(length=512), nullable=False),
        sa.Column("auth_type", sa.String(length=32), server_default="NONE", nullable=False),
        sa.Column("encrypted_credentials", sa.Text(), nullable=True),
        sa.Column("verify_tls", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("status", sa.String(length=32), server_default="CONNECTED", nullable=False),
        sa.Column("metric_mappings", sa.JSON(), nullable=False),
        sa.Column("last_connection_test_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_connection_test_success", sa.Boolean(), nullable=True),
        sa.Column("last_connection_test_error", sa.Text(), nullable=True),
        sa.Column("last_successful_connection_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("singleton_lock", name="uq_prometheus_singleton_lock"),
        sa.CheckConstraint("singleton_lock = 1", name="ck_prometheus_singleton"),
    )

    # ── 2. Create rollouts table ─────────────────────────────────────────────
    op.create_table(
        "rollouts",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("rollout_id", sa.String(length=64), nullable=False),
        sa.Column("feature_name", sa.String(length=128), nullable=False),
        sa.Column("environment", sa.String(length=128), nullable=False),
        sa.Column("experiment_id", sa.String(length=128), nullable=False),
        sa.Column("snapshot_id", sa.String(length=64), nullable=True),
        sa.Column("status", sa.String(length=32), server_default="DRAFT", nullable=False),
        sa.Column("is_experiment", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("rollout_type", sa.String(length=32), server_default="BOOLEAN_TOGGLE", nullable=False),
        sa.Column("control_variant", sa.String(length=64), server_default="control", nullable=False),
        sa.Column("treatment_variants", sa.JSON(), nullable=False),
        sa.Column("variant_allocations", sa.JSON(), nullable=False),
        sa.Column("guard_policy", sa.JSON(), nullable=False),
        sa.Column("required_metrics", sa.JSON(), nullable=False),
        sa.Column("minimum_traffic_per_window", sa.Integer(), server_default="100", nullable=False),
        sa.Column("config_version", sa.String(length=64), server_default="1.0.0", nullable=False),
        sa.Column("config_fingerprint", sa.String(length=64), server_default="", nullable=False),
        sa.Column("last_gate_status", sa.String(length=32), nullable=True),
        sa.Column("last_gate_assessment", sa.JSON(), nullable=True),
        sa.Column("last_guard_status", sa.String(length=32), nullable=True),
        sa.Column("last_guard_recommendation", sa.String(length=32), nullable=True),
        sa.Column("last_guard_assessment", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_rollouts_rollout_id", "rollouts", ["rollout_id"], unique=True)
    op.create_index("ix_rollouts_feature_name", "rollouts", ["feature_name"])
    op.create_index("ix_rollouts_environment", "rollouts", ["environment"])
    op.create_index("ix_rollouts_experiment_id", "rollouts", ["experiment_id"])
    op.create_index("ix_rollouts_status", "rollouts", ["status"])

    # ── 3. Create guard_states table ─────────────────────────────────────────
    op.create_table(
        "guard_states",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("rollout_id", sa.String(length=64), nullable=False),
        sa.Column("feature_name", sa.String(length=128), nullable=False),
        sa.Column("experiment_id", sa.String(length=128), nullable=False),
        sa.Column("current_status", sa.String(length=32), server_default="INSUFFICIENT_EVIDENCE", nullable=False),
        sa.Column("consecutive_breaches", sa.Integer(), server_default="0", nullable=False),
        sa.Column("consecutive_recoveries", sa.Integer(), server_default="0", nullable=False),
        sa.Column("last_window_key", sa.String(length=128), nullable=True),
        sa.Column("last_evaluated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_recommendation", sa.String(length=32), nullable=True),
        sa.Column("last_recommendation_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("state_payload", sa.JSON(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_guard_states_rollout_id", "guard_states", ["rollout_id"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_guard_states_rollout_id", table_name="guard_states")
    op.drop_table("guard_states")

    op.drop_index("ix_rollouts_status", table_name="rollouts")
    op.drop_index("ix_rollouts_experiment_id", table_name="rollouts")
    op.drop_index("ix_rollouts_environment", table_name="rollouts")
    op.drop_index("ix_rollouts_feature_name", table_name="rollouts")
    op.drop_index("ix_rollouts_rollout_id", table_name="rollouts")
    op.drop_table("rollouts")

    op.drop_table("prometheus_integrations")

