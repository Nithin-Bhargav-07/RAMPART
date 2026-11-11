"""Migrate singleton-admin to multi-user RBAC.

Revision ID: 0004
Revises: 0003
Create Date: 2026-11-11 14:15:00.000000

Changes:
- Removes singleton lock constraint and column from admin_users.
- Adds role column (ADMIN, OPERATOR, DEVELOPER) defaulting to ADMIN for existing users, OPERATOR for new.
- Adds is_active column (boolean, default True).
- Adds full_name column (optional string).
- Preserves existing administrator accounts, credentials, and sessions.
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "0004"
down_revision: Union[str, None] = "0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("admin_users") as batch_op:
        # 1. Drop singleton constraint and column
        batch_op.drop_constraint("ck_admin_singleton", type_="check")
        batch_op.drop_constraint("uq_admin_singleton_lock", type_="unique")
        batch_op.drop_column("singleton_lock")

        # 2. Add multi-user RBAC columns
        # Temporary server_default ensures existing rows are safely assigned ADMIN during migration
        batch_op.add_column(
            sa.Column("role", sa.String(length=32), server_default="ADMIN", nullable=False)
        )
        batch_op.add_column(
            sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False)
        )
        batch_op.add_column(
            sa.Column("full_name", sa.String(length=128), nullable=True)
        )
        batch_op.create_index("ix_admin_users_role", ["role"])
        batch_op.create_index("ix_admin_users_is_active", ["is_active"])

    # Ensure all existing administrator records have role 'ADMIN'
    op.execute("UPDATE admin_users SET role = 'ADMIN' WHERE role IS NULL OR role != 'ADMIN'")

    # Drop server_default on role column so new database inserts MUST explicitly provide a role
    with op.batch_alter_table("admin_users") as batch_op:
        batch_op.alter_column("role", server_default=None)


def downgrade() -> None:
    with op.batch_alter_table("admin_users") as batch_op:
        batch_op.drop_index("ix_admin_users_is_active")
        batch_op.drop_index("ix_admin_users_role")
        batch_op.drop_column("full_name")
        batch_op.drop_column("is_active")
        batch_op.drop_column("role")

        batch_op.add_column(
            sa.Column("singleton_lock", sa.Integer(), server_default="1", nullable=False)
        )
        batch_op.create_unique_constraint("uq_admin_singleton_lock", ["singleton_lock"])
        batch_op.create_check_constraint("ck_admin_singleton", "singleton_lock = 1")

