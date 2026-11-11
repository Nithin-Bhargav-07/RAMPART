"""Add email column and unique index to admin_users.

Revision ID: 0006
Revises: 0005
Create Date: 2026-11-11 16:30:00.000000

Changes:
- Adds email column (nullable string 256) to admin_users.
- Adds unique index ix_admin_users_email on admin_users.email.
- Preserves existing accounts and credentials.
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "0006"
down_revision: Union[str, None] = "0005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("admin_users") as batch_op:
        batch_op.add_column(
            sa.Column("email", sa.String(length=256), nullable=True)
        )
        batch_op.create_index("ix_admin_users_email", ["email"], unique=True)


def downgrade() -> None:
    with op.batch_alter_table("admin_users") as batch_op:
        batch_op.drop_index("ix_admin_users_email")
        batch_op.drop_column("email")
