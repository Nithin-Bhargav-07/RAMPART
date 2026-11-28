"""Integration tests verifying RAMPART application and auth against real PostgreSQL."""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

import pytest
from alembic import command as alembic_command
from alembic.config import Config as AlembicConfig
from alembic.script import ScriptDirectory
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, text
from sqlalchemy.engine.url import make_url
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.auth.models import AdminSession, AdminUser
from app.auth.security import hash_password, hash_session_token
from app.config import Settings, get_settings
from app.database import get_db
from app.main import create_app

PG_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql://rampart:rampart_secret@localhost:5432/rampart_test",
)

_FORBIDDEN_DB_NAMES = frozenset(
    {"rampart", "postgres", "template0", "template1", "production", "prod", "staging"}
)


def _validate_safe_test_db(url: str) -> str:
    """Ensure PostgreSQL integration tests target an isolated test database, never 'rampart'."""
    parsed = make_url(url)
    db_name = (parsed.database or "").strip()
    lower_name = db_name.lower()
    if not db_name or lower_name in _FORBIDDEN_DB_NAMES:
        raise RuntimeError(
            f"Refusing to run destructive PostgreSQL integration tests against protected database '{db_name}'."
        )
    if db_name != "rampart_test" and "test" not in lower_name:
        raise RuntimeError(
            f"Refusing to run PostgreSQL integration tests against non-test database '{db_name}'. "
            "Use 'rampart_test' or a database name containing 'test'."
        )
    return db_name


def is_postgres_available() -> bool:
    """Check whether isolated PostgreSQL test database is reachable."""
    _validate_safe_test_db(PG_URL)
    try:
        engine = create_engine(PG_URL, connect_args={"connect_timeout": 2})
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        engine.dispose()
        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(
    not is_postgres_available(),
    reason="Isolated PostgreSQL test database (rampart_test) not reachable on localhost:5432",
)


@pytest.fixture(scope="session")
def pg_migrated_db() -> str:
    """Run Alembic upgrade head once per session against the isolated PostgreSQL test database."""
    expected_db = _validate_safe_test_db(PG_URL)
    alembic_cfg = AlembicConfig("alembic.ini")
    alembic_cfg.set_main_option("sqlalchemy.url", PG_URL)
    expected_head = ScriptDirectory.from_config(alembic_cfg).get_current_head()

    alembic_command.upgrade(alembic_cfg, "head")

    engine = create_engine(PG_URL)
    try:
        with engine.connect() as conn:
            current_db = conn.execute(text("SELECT current_database()")).scalar()
            assert current_db == expected_db, (
                f"Expected isolated test DB '{expected_db}', connected to '{current_db}'."
            )
            current_rev = conn.execute(text("SELECT version_num FROM alembic_version")).scalar()
            assert current_rev == expected_head, (
                f"Expected Alembic head '{expected_head}', got '{current_rev}'."
            )
            cols = {
                row[0]
                for row in conn.execute(
                    text(
                        "SELECT column_name FROM information_schema.columns "
                        "WHERE table_name = 'admin_users'"
                    )
                ).fetchall()
            }
            assert "email" in cols, "Expected 'admin_users.email' column after Alembic upgrade."
    finally:
        engine.dispose()

    return expected_db


@pytest.fixture
def pg_session_factory(pg_migrated_db: str):
    """Create sessionmaker for isolated PostgreSQL test DB and truncate tables before each test."""
    engine = create_engine(PG_URL)
    TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    # Double-check target DB name immediately before any TRUNCATE
    with engine.begin() as conn:
        current_db = conn.execute(text("SELECT current_database()")).scalar()
        assert current_db == pg_migrated_db and current_db != "rampart"
        conn.execute(text("TRUNCATE TABLE admin_sessions, admin_users, chronicle_events CASCADE;"))

    yield TestingSession

    # Clean tables after test run
    with engine.begin() as conn:
        current_db = conn.execute(text("SELECT current_database()")).scalar()
        assert current_db == pg_migrated_db and current_db != "rampart"
        conn.execute(text("TRUNCATE TABLE admin_sessions, admin_users, chronicle_events CASCADE;"))

    engine.dispose()


@pytest.fixture
def pg_client(pg_session_factory):
    """Create TestClient connected to real PostgreSQL."""
    app = create_app()

    def override_get_db():
        session = pg_session_factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def override_get_settings():
        return Settings(
            DATABASE_URL=PG_URL,
            SECRET_KEY="test_pg_secret_key_at_least_32_characters_long",
            COOKIE_SECURE=False,
        )

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = override_get_settings

    with TestClient(app) as client:
        client.db_factory = pg_session_factory
        yield client
    app.dependency_overrides.clear()


class TestPostgresDatabaseCompatibility:
    def test_postgres_setup_and_login_flow(self, pg_client: TestClient) -> None:
        """Verify full lifecycle in PostgreSQL: setup, login, me, and logout."""
        settings = get_settings()

        # 1. Setup Status
        status_resp = pg_client.get("/api/v1/auth/setup-status")
        assert status_resp.status_code == 200
        assert status_resp.json() == {"setup_required": True}

        # 2. Initial Setup
        setup_resp = pg_client.post(
            "/api/v1/auth/setup",
            json={"username": "pg_admin", "password": "PgSecurePassword2026!"},
        )
        assert setup_resp.status_code == 201
        data = setup_resp.json()
        assert data["authenticated"] is True
        assert data["user"]["username"] == "pg_admin"
        csrf_token = data["csrf_token"]
        cookie_val = pg_client.cookies.get(settings.SESSION_COOKIE_NAME)
        assert cookie_val is not None

        # 3. Direct DB check in PostgreSQL: raw token must NOT be in DB
        db = pg_client.db_factory()
        try:
            sessions = db.execute(select(AdminSession)).scalars().all()
            assert len(sessions) == 1
            stored = sessions[0]
            assert stored.session_token_hash != cookie_val
            assert stored.session_token_hash == hash_session_token(cookie_val)
        finally:
            db.close()

        # 4. Authenticated /me endpoint
        me_resp = pg_client.get("/api/v1/auth/me")
        assert me_resp.status_code == 200
        assert me_resp.json()["user"]["username"] == "pg_admin"

        # 5. Logout with CSRF
        logout_resp = pg_client.post(
            "/api/v1/auth/logout",
            headers={settings.CSRF_HEADER_NAME: csrf_token},
        )
        assert logout_resp.status_code == 200

        # 6. Post-logout /me fails
        me_after = pg_client.get("/api/v1/auth/me")
        assert me_after.status_code == 401

    def test_postgres_multi_user_and_unique_username_enforcement(self, pg_client: TestClient) -> None:
        """Verify that PostgreSQL supports multiple users and rejects duplicate usernames."""
        # Initial setup via API
        setup_resp = pg_client.post(
            "/api/v1/auth/setup",
            json={"username": "pg_admin1", "password": "Password2026!One"},
        )
        assert setup_resp.status_code == 201

        db = pg_client.db_factory()
        try:
            # 1. Multi-user: inserting a second user with distinct username succeeds
            second_user = AdminUser(
                username="pg_operator1",
                password_hash=hash_password("Password2026!Two"),
                role="OPERATOR",
                is_active=True,
                full_name="Postgres Operator",
            )
            db.add(second_user)
            db.commit()
            db.refresh(second_user)
            assert second_user.id is not None
            assert second_user.role == "OPERATOR"

            # 2. Attempting to insert a duplicate username must violate unique constraint
            duplicate_user = AdminUser(
                username="pg_admin1",
                password_hash=hash_password("Password2026!Three"),
                role="DEVELOPER",
            )
            db.add(duplicate_user)
            with pytest.raises(IntegrityError) as exc_info:
                db.commit()
            assert "uq_admin_users_username" in str(exc_info.value) or "duplicate key" in str(exc_info.value)
            db.rollback()

            # 3. Attempting to insert without role violates NOT NULL (no privileged default to ADMIN)
            no_role_user = AdminUser(
                username="pg_no_role",
                password_hash=hash_password("Password2026!Four"),
            )
            db.add(no_role_user)
            with pytest.raises(IntegrityError) as exc_info:
                db.commit()
            assert "null value in column \"role\"" in str(exc_info.value) or "violates not-null constraint" in str(exc_info.value)
            db.rollback()
        finally:
            db.close()

    def test_postgres_password_rotation_revokes_other_sessions(
        self, pg_client: TestClient
    ) -> None:
        """Verify session invalidation on password change in PostgreSQL."""
        username = "rot_admin"
        old_pwd = "OldPassword2026!"
        new_pwd = "NewPassword2026!"
        settings = get_settings()

        # Initial Setup (Session 1)
        resp1 = pg_client.post(
            "/api/v1/auth/setup",
            json={"username": username, "password": old_pwd},
        )
        assert resp1.status_code == 201
        session1_token = pg_client.cookies.get(settings.SESSION_COOKIE_NAME)
        session1_csrf = resp1.json()["csrf_token"]

        # Login to create Session 2
        pg_client.cookies.clear()
        resp2 = pg_client.post(
            "/api/v1/auth/login",
            json={"username": username, "password": old_pwd},
        )
        assert resp2.status_code == 200
        session2_token = pg_client.cookies.get(settings.SESSION_COOKIE_NAME)
        assert session2_token != session1_token

        # In Session 1, rotate password
        pg_client.cookies.set(settings.SESSION_COOKIE_NAME, session1_token)
        chg_resp = pg_client.post(
            "/api/v1/auth/password",
            json={"current_password": old_pwd, "new_password": new_pwd},
            headers={settings.CSRF_HEADER_NAME: session1_csrf},
        )
        assert chg_resp.status_code == 200

        # Session 1 remains active
        assert pg_client.get("/api/v1/auth/me").status_code == 200

        # Session 2 is revoked in PostgreSQL
        pg_client.cookies.set(settings.SESSION_COOKIE_NAME, session2_token)
        assert pg_client.get("/api/v1/auth/me").status_code == 401

    def test_postgres_session_expiry_handling(self, pg_client: TestClient) -> None:
        """Verify that timezone-aware expiration works seamlessly with PostgreSQL timestamptz."""
        pg_client.post(
            "/api/v1/auth/setup",
            json={"username": "exp_admin", "password": "ExpPassword2026!"},
        )
        settings = get_settings()
        token = pg_client.cookies.get(settings.SESSION_COOKIE_NAME)
        token_hash = hash_session_token(token)

        # Set expiration to past in PostgreSQL
        db = pg_client.db_factory()
        try:
            sess = (
                db.execute(
                    select(AdminSession).where(AdminSession.session_token_hash == token_hash)
                )
                .scalars()
                .one()
            )
            sess.expires_at = datetime.now(timezone.utc) - timedelta(minutes=10)
            db.commit()
        finally:
            db.close()

        # Request fails with 401
        assert pg_client.get("/api/v1/auth/me").status_code == 401

        # Check DB: is_revoked set to True
        db = pg_client.db_factory()
        try:
            sess = (
                db.execute(
                    select(AdminSession).where(AdminSession.session_token_hash == token_hash)
                )
                .scalars()
                .one()
            )
            assert sess.is_revoked is True
        finally:
            db.close()

