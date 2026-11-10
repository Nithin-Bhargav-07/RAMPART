"""Add Flagsmith integration and snapshot persistence tables.

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-10 11:15:00.000000

Creates:
- flagsmith_integrations: single-tenant integration configuration and status
- flagsmith_snapshots: immutable normalized configuration snapshot records
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── 1. Create flagsmith_integrations table ────────────────────────────────
    op.create_table(
        "flagsmith_integrations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("singleton_lock", sa.Integer(), server_default="1", nullable=False),
        sa.Column("api_url", sa.String(length=512), nullable=False),
        sa.Column("encrypted_master_api_key", sa.Text(), nullable=False),
        sa.Column("master_api_key_last_four", sa.String(length=8), nullable=False),
        sa.Column("status", sa.String(length=32), server_default="CONNECTED", nullable=False),
        sa.Column("selected_project_id", sa.Integer(), nullable=True),
        sa.Column("selected_project_name", sa.String(length=128), nullable=True),
        sa.Column("selected_environment_id", sa.Integer(), nullable=True),
        sa.Column("selected_environment_name", sa.String(length=128), nullable=True),
        sa.Column("selected_environment_api_key", sa.Text(), nullable=True),
        sa.Column("last_connection_test_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_connection_test_success", sa.Boolean(), nullable=True),
        sa.Column("last_connection_test_error", sa.Text(), nullable=True),
        sa.Column("last_successful_connection_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_snapshot_retrieval_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("singleton_lock", name="uq_flagsmith_singleton_lock"),
        sa.CheckConstraint("singleton_lock = 1", name="ck_flagsmith_singleton"),
    )

    # ── 2. Create flagsmith_snapshots table ───────────────────────────────────
    op.create_table(
        "flagsmith_snapshots",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("snapshot_id", sa.String(length=64), nullable=False),
        sa.Column("project_id", sa.Integer(), nullable=False),
        sa.Column("project_name", sa.String(length=128), nullable=False),
        sa.Column("environment_id", sa.Integer(), nullable=False),
        sa.Column("environment_name", sa.String(length=128), nullable=False),
        sa.Column("fingerprint", sa.String(length=64), nullable=False),
        sa.Column("completeness", sa.String(length=32), nullable=False),
        sa.Column("is_trusted", sa.Boolean(), nullable=False),
        sa.Column("features_count", sa.Integer(), nullable=False),
        sa.Column("feature_states_count", sa.Integer(), nullable=False),
        sa.Column("segments_count", sa.Integer(), nullable=False),
        sa.Column("feature_segments_count", sa.Integer(), nullable=False),
        sa.Column("issues", sa.JSON(), nullable=False),
        sa.Column("normalized_snapshot", sa.JSON(), nullable=False),
        sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_flagsmith_snapshots_snapshot_id", "flagsmith_snapshots", ["snapshot_id"], unique=True)
    op.create_index("ix_flagsmith_snapshots_project_id", "flagsmith_snapshots", ["project_id"], unique=False)
    op.create_index("ix_flagsmith_snapshots_environment_id", "flagsmith_snapshots", ["environment_id"], unique=False)
    op.create_index("ix_flagsmith_snapshots_fingerprint", "flagsmith_snapshots", ["fingerprint"], unique=False)
    op.create_index("ix_flagsmith_snapshots_completeness", "flagsmith_snapshots", ["completeness"], unique=False)
    op.create_index("ix_flagsmith_snapshots_is_trusted", "flagsmith_snapshots", ["is_trusted"], unique=False)
    op.create_index("ix_flagsmith_snapshots_created_at", "flagsmith_snapshots", ["created_at"], unique=False)


def downgrade() -> None:
    op.drop_table("flagsmith_snapshots")
    op.drop_table("flagsmith_integrations")

