"""Add snapshot provenance and integration_id columns to flagsmith_snapshots.

Revision ID: 0007
Revises: 0006
Create Date: 2026-11-19 19:15:00.000000

Changes:
- Adds provenance column (String 32, not null, server_default='SYNTHETIC_FIXTURE').
- Adds integration_id column (Integer, nullable).
- Adds index ix_flagsmith_snapshots_provenance on flagsmith_snapshots.provenance.
- Adds index ix_flagsmith_snapshots_integration_id on flagsmith_snapshots.integration_id.
- Historical safety: Existing records default safely to SYNTHETIC_FIXTURE.
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "0007"
down_revision: Union[str, None] = "0006"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("flagsmith_snapshots") as batch_op:
        batch_op.add_column(
            sa.Column(
                "provenance",
                sa.String(length=32),
                nullable=False,
                server_default="SYNTHETIC_FIXTURE",
            )
        )
        batch_op.add_column(
            sa.Column(
                "integration_id",
                sa.Integer(),
                nullable=True,
            )
        )
        batch_op.create_index(
            "ix_flagsmith_snapshots_provenance", ["provenance"], unique=False
        )
        batch_op.create_index(
            "ix_flagsmith_snapshots_integration_id", ["integration_id"], unique=False
        )


def downgrade() -> None:
    with op.batch_alter_table("flagsmith_snapshots") as batch_op:
        batch_op.drop_index("ix_flagsmith_snapshots_integration_id")
        batch_op.drop_index("ix_flagsmith_snapshots_provenance")
        batch_op.drop_column("integration_id")
        batch_op.drop_column("provenance")

