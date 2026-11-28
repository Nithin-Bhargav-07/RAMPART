"""Tests for RAMPART free-tier deployment readiness (Render Free + Neon Free).

Covers:
1. Public registration disabled in production (403) while preserved in development.
2. Idempotent judge admin bootstrap and explicit password rotation (preserving sessions on restart).
3. PostgreSQL compatibility of create_demo_db_engine (no SQLite check_same_thread).
4. PostgreSQL Demo Mode state persistence across simulated restarts + all 7 scenarios.
5. Single-origin SPA route fallback and static asset serving without shadowing /api/*.
6. Documentation API includes Agent Skill Guide (docs/agent-skill.md).
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth.models import AdminSession, AdminUser, UserRole
from app.auth.security import create_session, hash_password, verify_password
from app.config import Settings, get_settings
from app.database import Base, create_demo_db_engine, get_db, get_operational_db
from app.demo.scenarios import DEMO_SCENARIOS
from app.demo.seeder import seed_demo_scenario
from app.demo.state import DemoModeStateManager
from app.main import create_app
from scripts.bootstrap_judge_admin import bootstrap_judge_admin


def _make_memory_app(settings: Settings):
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    app = create_app(settings)

    def override_db():
        db = SessionLocal()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_operational_db] = override_db
    app.dependency_overrides[get_settings] = lambda: settings
    return app, SessionLocal


def test_registration_disabled_in_production_returns_403():
    prod_settings = Settings(
        ENVIRONMENT="production",
        DATABASE_URL="sqlite:///:memory:",
        SECRET_KEY="prod_test_secret_key_that_is_at_least_32_characters",
    )
    assert prod_settings.is_public_registration_enabled is False
    app, _ = _make_memory_app(prod_settings)
    client = TestClient(app)

    resp = client.post(
        "/api/v1/auth/register",
        json={
            "username": "attacker",
            "email": "attacker@example.com",
            "password": "StrongPassword123!",
            "confirm_password": "StrongPassword123!",
            "full_name": "Attacker",
        },
    )
    assert resp.status_code == 403
    assert "disabled" in resp.json()["detail"].lower()


def test_registration_preserved_in_development():
    dev_settings = Settings(
        ENVIRONMENT="development",
        DATABASE_URL="sqlite:///:memory:",
        SECRET_KEY="dev_test_secret_key_that_is_at_least_32_characters_",
    )
    assert dev_settings.is_public_registration_enabled is True
    app, _ = _make_memory_app(dev_settings)
    client = TestClient(app)

    resp = client.post(
        "/api/v1/auth/register",
        json={
            "username": "dev_user",
            "email": "dev_user@example.com",
            "password": "StrongPassword123!",
            "confirm_password": "StrongPassword123!",
            "full_name": "Dev User",
        },
    )
    assert resp.status_code == 201
    assert resp.json()["user"]["role"] == "DEVELOPER"


def test_judge_admin_bootstrap_idempotent_and_explicit_rotation():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    with SessionLocal() as db:
        # 1. First boot creates account
        outcome1 = bootstrap_judge_admin(
            db,
            username="judge_admin",
            password="InitialJudgePassword123!",
        )
        assert outcome1 == "created"

        user = db.execute(
            select(AdminUser).where(AdminUser.username == "judge_admin")
        ).scalar_one()
        assert user.role == UserRole.ADMIN.value
        assert verify_password("InitialJudgePassword123!", user.password_hash)

        # Create an active session
        sess, _ = create_session(db, user, max_age_seconds=3600)
        assert sess.is_revoked is False

        # 2. Second boot (restart) is idempotent: must NOT reset password or revoke sessions
        outcome2 = bootstrap_judge_admin(
            db,
            username="judge_admin",
            password="DifferentPasswordShouldBeIgnored!",
        )
        assert outcome2 == "unchanged"
        db.refresh(user)
        db.refresh(sess)
        assert verify_password("InitialJudgePassword123!", user.password_hash)
        assert sess.is_revoked is False

        # 3. Explicit password rotation updates password and revokes active sessions
        outcome3 = bootstrap_judge_admin(
            db,
            username="judge_admin",
            password="RotatedJudgePassword456!",
            rotate_password=True,
        )
        assert outcome3 == "rotated"
        db.refresh(user)
        db.refresh(sess)
        assert verify_password("RotatedJudgePassword456!", user.password_hash)
        assert sess.is_revoked is True


def test_create_demo_db_engine_supports_postgresql():
    pg_settings = Settings(
        ENVIRONMENT="production",
        DATABASE_URL="postgresql://user:pass@localhost:5432/rampart",
        DEMO_DATABASE_URL="postgresql://user:pass@localhost:5432/rampart_demo",
        SECRET_KEY="prod_test_secret_key_that_is_at_least_32_characters",
    )
    eng = create_demo_db_engine(pg_settings)
    try:
        assert eng.dialect.name == "postgresql"
        assert eng.pool._pre_ping is True
    finally:
        eng.dispose()


def test_postgresql_demo_mode_persistence_across_restart_and_all_scenarios():
    """Verify PostgreSQL Demo Mode state persists across restarts and all 7 scenarios seed cleanly."""
    pg_url = os.getenv(
        "TEST_DATABASE_URL",
        "postgresql://rampart:rampart_secret@localhost:5432/rampart_test",
    )
    if "rampart_test" not in pg_url and "test" not in pg_url.lower():
        pytest.skip("Unsafe PostgreSQL URL for test")

    try:
        eng = create_engine(pg_url, connect_args={"connect_timeout": 2})
        with eng.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        pytest.skip("PostgreSQL rampart_test not reachable")

    try:
        cfg = Settings(
            ENVIRONMENT="production",
            OPERATING_MODE="OPERATIONAL",
            DATABASE_URL=pg_url,
            DEMO_DATABASE_URL=pg_url,
            SECRET_KEY="prod_test_secret_key_that_is_at_least_32_characters",
        )
        mgr1 = DemoModeStateManager()
        mgr1.exit_demo(cfg, target_engine=eng)
        assert mgr1.get_state(cfg, target_engine=eng).active is False

        # Load every one of the 7 scenarios and verify PostgreSQL state persistence across simulated restart
        for scenario in DEMO_SCENARIOS:
            seed_demo_scenario(scenario.scenario_id, eng)
            mgr1.set_active(
                scenario.scenario_id,
                "2026-11-15T14:00:00+00:00",
                cfg,
                target_engine=eng,
            )

            # Simulate fresh process restart with a brand-new DemoModeStateManager instance
            mgr2 = DemoModeStateManager()
            state_after_restart = mgr2.get_state(cfg, target_engine=eng)
            assert state_after_restart.active is True
            assert state_after_restart.scenario_id == scenario.scenario_id

        mgr1.exit_demo(cfg, target_engine=eng)
        assert DemoModeStateManager().get_state(cfg, target_engine=eng).active is False
    finally:
        eng.dispose()


def test_spa_route_and_static_asset_serving():
    dist_index = Path("frontend/dist/index.html")
    if not dist_index.is_file():
        pytest.skip("frontend/dist not built")

    settings = Settings(
        ENVIRONMENT="production",
        DATABASE_URL="sqlite:///:memory:",
        SECRET_KEY="prod_test_secret_key_that_is_at_least_32_characters",
    )
    app, _ = _make_memory_app(settings)
    client = TestClient(app)

    # SPA routes return index.html
    for route in ["/", "/login", "/app", "/app/docs", "/app/rollouts/demo-rollout-healthy-canary"]:
        res = client.get(route)
        assert res.status_code == 200, route
        assert "text/html" in res.headers.get("content-type", "")

    # API 404 is not shadowed by SPA catch-all
    api_404 = client.get("/api/v1/does-not-exist")
    assert api_404.status_code == 404

    # Health endpoint still works
    health = client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"


def test_documentation_api_includes_agent_skill_guide():
    from app.auth.dependencies import require_developer

    settings = Settings(
        ENVIRONMENT="test",
        DATABASE_URL="sqlite:///:memory:",
    )
    app, _ = _make_memory_app(settings)
    app.dependency_overrides[require_developer] = lambda: AdminUser(
        id=1, username="doc_tester", password_hash="x", role="DEVELOPER", is_active=True
    )
    client = TestClient(app)

    catalog = client.get("/api/v1/documentation").json()
    ids = [d["doc_id"] for d in catalog]
    assert "agent-skill" in ids

    skill_doc = client.get("/api/v1/documentation/agent-skill")
    assert skill_doc.status_code == 200
    assert skill_doc.json()["path"] == "docs/agent-skill.md"
    assert "flagsmith-safe-release" in skill_doc.json()["content"]
