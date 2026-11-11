"""Tests for Alembic schema migrations."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


class TestAlembicMigrations:
    @pytest.fixture
    def temp_sqlite_db(self):
        """Create a temporary SQLite file for testing Alembic migrations."""
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
            tmp_path = tmp.name
        yield tmp_path
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

    def test_alembic_upgrade_and_downgrade(self, temp_sqlite_db: str) -> None:
        db_url = f"sqlite:///{temp_sqlite_db}"
        project_root = Path(__file__).resolve().parent.parent

        alembic_cfg = Config(str(project_root / "alembic.ini"))
        alembic_cfg.set_main_option("sqlalchemy.url", db_url)
        alembic_cfg.set_main_option("script_location", str(project_root / "alembic"))

        # 1. Run upgrade to head
        command.upgrade(alembic_cfg, "head")

        # 2. Inspect created tables
        engine = create_engine(db_url)
        inspector = inspect(engine)
        tables = set(inspector.get_table_names())

        assert "chronicle_events" in tables
        assert "admin_users" in tables
        assert "admin_sessions" in tables
        assert "flagsmith_integrations" in tables
        assert "flagsmith_snapshots" in tables
        assert "prometheus_integrations" in tables
        assert "rollouts" in tables
        assert "guard_states" in tables
        assert "investigations" in tables
        assert "investigation_notes" in tables
        assert "rollout_lifecycle_transitions" in tables

        # Verify admin_users columns (0004 multi-user RBAC schema)
        admin_cols_raw = inspector.get_columns("admin_users")
        user_cols = {col["name"] for col in admin_cols_raw}
        assert {
            "id",
            "username",
            "password_hash",
            "role",
            "is_active",
            "full_name",
            "created_at",
            "updated_at",
            "last_login_at",
        }.issubset(user_cols)
        assert "singleton_lock" not in user_cols

        # Verify role column has no privileged server default and is not nullable
        role_col = next(col for col in admin_cols_raw if col["name"] == "role")
        assert role_col["nullable"] is False
        assert role_col["default"] is None

        # Verify admin_sessions columns
        session_cols = {col["name"] for col in inspector.get_columns("admin_sessions")}
        assert {
            "id",
            "session_token_hash",
            "user_id",
            "csrf_token",
            "created_at",
            "expires_at",
            "is_revoked",
        }.issubset(session_cols)

        # Verify chronicle_events columns
        chronicle_cols = {col["name"] for col in inspector.get_columns("chronicle_events")}
        assert {"id", "event_id", "stream_key", "stream_sequence", "event_type", "payload", "event_hash"}.issubset(
            chronicle_cols
        )

        # Verify investigations columns (0005 migration)
        inv_cols = {col["name"] for col in inspector.get_columns("investigations")}
        assert {
            "id",
            "investigation_id",
            "rollout_id",
            "finding_key",
            "title",
            "severity",
            "status",
            "assignee_id",
            "occurrence_count",
            "evaluation_history",
        }.issubset(inv_cols)

        # Verify investigation_notes columns
        note_cols = {col["name"] for col in inspector.get_columns("investigation_notes")}
        assert {"id", "note_id", "investigation_id", "author_id", "content", "created_at"}.issubset(note_cols)

        # Verify rollout_lifecycle_transitions columns
        trans_cols = {col["name"] for col in inspector.get_columns("rollout_lifecycle_transitions")}
        assert {"id", "rollout_id", "from_state", "to_state", "created_at"}.issubset(trans_cols)

        # 3. Run downgrade to base
        command.downgrade(alembic_cfg, "base")

        inspector_after = inspect(engine)
        remaining_tables = set(inspector_after.get_table_names())
        assert "admin_sessions" not in remaining_tables
        assert "admin_users" not in remaining_tables
        assert "chronicle_events" not in remaining_tables
        assert "flagsmith_integrations" not in remaining_tables
        assert "flagsmith_snapshots" not in remaining_tables

        engine.dispose()

