"""Add persistent investigations, investigation notes, and rollout lifecycle transitions.

Revision ID: 0005
Revises: 0004
Create Date: 2026-11-11 15:30:00.000000

Changes:
- Creates 'investigations' table with stable finding identity, deduplication index, and evaluation history.
- Creates 'investigation_notes' table for append-only timestamped notes.
- Creates 'rollout_lifecycle_transitions' table for explicit state transition tracking.
- Protects historical investigations with RESTRICT foreign keys.
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "0005"
down_revision: Union[str, None] = "0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Rollout Lifecycle Transitions Table
    op.create_table(
        "rollout_lifecycle_transitions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "rollout_id",
            sa.String(length=64),
            sa.ForeignKey("rollouts.rollout_id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("from_state", sa.String(length=32), nullable=False),
        sa.Column("to_state", sa.String(length=32), nullable=False),
        sa.Column(
            "actor_id",
            sa.Integer(),
            sa.ForeignKey("admin_users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("actor_username", sa.String(length=64), nullable=True),
        sa.Column("reason", sa.String(length=500), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index(
        "ix_rollout_lifecycle_transitions_rollout_id",
        "rollout_lifecycle_transitions",
        ["rollout_id"],
    )

    # 2. Investigations Table
    op.create_table(
        "investigations",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("investigation_id", sa.String(length=64), nullable=False),
        sa.Column(
            "rollout_id",
            sa.String(length=64),
            sa.ForeignKey("rollouts.rollout_id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("finding_key", sa.String(length=128), nullable=False),
        sa.Column("title", sa.String(length=256), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("severity", sa.String(length=32), server_default="AT_RISK", nullable=False),
        sa.Column("status", sa.String(length=32), server_default="OPEN", nullable=False),
        sa.Column(
            "assignee_id",
            sa.Integer(),
            sa.ForeignKey("admin_users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "created_by_id",
            sa.Integer(),
            sa.ForeignKey("admin_users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("resolution_reason", sa.Text(), nullable=True),
        sa.Column("dismissal_reason", sa.Text(), nullable=True),
        sa.Column("occurrence_count", sa.Integer(), server_default="1", nullable=False),
        sa.Column("evaluation_history", sa.JSON(), server_default="[]", nullable=False),
        sa.Column(
            "first_seen_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "last_seen_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("dismissed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_investigations_investigation_id", "investigations", ["investigation_id"], unique=True)
    op.create_index("ix_investigations_rollout_id", "investigations", ["rollout_id"])
    op.create_index("ix_investigations_finding_key", "investigations", ["finding_key"])
    op.create_index("ix_investigations_status", "investigations", ["status"])
    op.create_index("ix_investigations_assignee_id", "investigations", ["assignee_id"])

    # Partial unique index enforcing single active investigation per finding per rollout
    op.create_index(
        "uq_active_investigation_per_finding",
        "investigations",
        ["rollout_id", "finding_key"],
        unique=True,
        postgresql_where=sa.text("status NOT IN ('RESOLVED', 'DISMISSED')"),
        sqlite_where=sa.text("status NOT IN ('RESOLVED', 'DISMISSED')"),
    )

    # 3. Investigation Notes Table
    op.create_table(
        "investigation_notes",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("note_id", sa.String(length=64), nullable=False),
        sa.Column(
            "investigation_id",
            sa.String(length=64),
            sa.ForeignKey("investigations.investigation_id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "author_id",
            sa.Integer(),
            sa.ForeignKey("admin_users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_investigation_notes_note_id", "investigation_notes", ["note_id"], unique=True)
    op.create_index("ix_investigation_notes_investigation_id", "investigation_notes", ["investigation_id"])
    op.create_index("ix_investigation_notes_author_id", "investigation_notes", ["author_id"])


def downgrade() -> None:
    op.drop_index("uq_active_investigation_per_finding", table_name="investigations")
    op.drop_table("investigation_notes")
    op.drop_table("investigations")
    op.drop_table("rollout_lifecycle_transitions")

