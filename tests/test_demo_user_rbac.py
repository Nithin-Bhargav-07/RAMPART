"""Tests for the dedicated least-privileged public demo account (rampart_judge).

Covers all requirements:
1. Demo account provisioning (both via bootstrap_demo_user and app startup lifespan).
2. Correct password authentication via /api/v1/auth/login.
3. Incorrect password rejection (401).
4. Idempotent provisioning across repeated startup (no duplicate users, no password reset).
5. Existing administrator credentials remain unchanged and non-DEMO accounts are never overwritten.
6. Demo account can access permitted pages and read-only APIs.
7. Demo account cannot access administrator-only APIs (/api/v1/users/*).
8. Demo account cannot modify operational rollout data or post operational investigation notes.
9. Demo account can switch Demo Mode scenarios, reset, and exit without touching operational DB.
10. Demo account cannot modify live integration settings or change the shared demo password.
11. Missing environment variables do not break application startup.
12. Public registration remains disabled in production (403) even with demo user enabled.
"""

from __future__ import annotations

from typing import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth.demo_user import bootstrap_demo_user, ensure_demo_user_provisioned
from app.auth.models import AdminUser, UserRole
from app.auth.security import hash_password, verify_password
from app.config import Settings, get_settings
from app.database import Base, get_db, get_demo_db, get_operational_db
from app.demo.state import demo_state_manager
from app.main import create_app
from app.rollouts.db_models import RolloutRecord
from scripts.bootstrap_demo_user import main as bootstrap_demo_cli_main


def _build_isolated_env(
    *,
    demo_username: str | None = "rampart_judge",
    demo_password: str | None = "JudgeDemoPass2026!",
    environment: str = "production",
):
    op_engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    demo_engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=op_engine)
    Base.metadata.create_all(bind=demo_engine)

    OpSession = sessionmaker(bind=op_engine, autoflush=False, expire_on_commit=False)
    DemoSession = sessionmaker(bind=demo_engine, autoflush=False, expire_on_commit=False)

    settings = Settings(
        ENVIRONMENT=environment,
        OPERATING_MODE="OPERATIONAL",
        DATABASE_URL="sqlite:///:memory:",
        DEMO_DATABASE_URL="sqlite:///:memory:",
        SECRET_KEY="test_secret_key_for_demo_user_rbac_at_least_32_chars",
        ALLOW_PUBLIC_REGISTRATION=False,
        DEMO_USER_USERNAME=demo_username,
        DEMO_USER_PASSWORD=demo_password,
        MONITORING_WORKER_ENABLED=False,
    )

    app = create_app(settings)
    app.state.engine = op_engine
    app.state.session_factory = OpSession
    app.state.demo_engine = demo_engine

    def override_op_db() -> Generator[Session, None, None]:
        db = OpSession()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def override_demo_db() -> Generator[Session, None, None]:
        db = DemoSession()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def override_get_db() -> Generator[Session, None, None]:
        snap = demo_state_manager.get_state(settings, target_engine=demo_engine)
        if snap.active:
            yield from override_demo_db()
        else:
            yield from override_op_db()

    app.dependency_overrides[get_operational_db] = override_op_db
    app.dependency_overrides[get_demo_db] = override_demo_db
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = lambda: settings

    return app, op_engine, demo_engine, OpSession, DemoSession, settings


def _make_operational_rollout(rollout_id: str, feature_name: str) -> RolloutRecord:
    return RolloutRecord(
        rollout_id=rollout_id,
        feature_name=feature_name,
        environment="production",
        experiment_id=f"exp_{rollout_id}",
        status="ACTIVE",
        is_experiment=True,
        rollout_type="CANARY",
        control_variant="control",
        treatment_variants=["canary"],
        variant_allocations=[
            {"variant": "control", "percentage": 90.0},
            {"variant": "canary", "percentage": 10.0},
        ],
        guard_policy={"max_error_rate_delta": 0.02},
        required_metrics=["error_rate"],
        minimum_traffic_per_window=100,
    )


def _login_demo(client: TestClient, username: str = "rampart_judge", password: str = "JudgeDemoPass2026!") -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["authenticated"] is True
    assert data["user"]["username"] == username
    assert data["user"]["role"] == UserRole.DEMO.value
    return {"X-CSRF-Token": data["csrf_token"]}


def test_demo_user_provisioned_on_startup_and_idempotent():
    app, _, _, OpSession, _, settings = _build_isolated_env()

    # First startup provisions rampart_judge with DEMO role
    with TestClient(app) as client:
        headers = _login_demo(client)
        assert headers["X-CSRF-Token"]

        # Incorrect password is rejected
        bad = client.post(
            "/api/v1/auth/login",
            json={"username": "rampart_judge", "password": "WrongPassword123!"},
        )
        assert bad.status_code == 401

    # Simulate second startup with a different DEMO_USER_PASSWORD in env:
    # password must NOT be reset on restart and no duplicate user is created.
    with OpSession() as db:
        users = db.execute(select(AdminUser).where(AdminUser.username == "rampart_judge")).scalars().all()
        assert len(users) == 1
        original_hash = users[0].password_hash

    restarted_settings = settings.model_copy(update={"DEMO_USER_PASSWORD": "DifferentPassword999!"})
    outcome = ensure_demo_user_provisioned(restarted_settings, session_factory=OpSession)
    assert outcome == "unchanged"

    with OpSession() as db:
        users = db.execute(select(AdminUser).where(AdminUser.username == "rampart_judge")).scalars().all()
        assert len(users) == 1
        assert users[0].password_hash == original_hash
        assert verify_password("JudgeDemoPass2026!", users[0].password_hash)


def test_existing_admin_credentials_unchanged_and_no_conflict_overwrite():
    app, _, _, OpSession, _, settings = _build_isolated_env(
        demo_username="existing_admin",
        demo_password="AttemptOverwritePassword!",
    )

    with OpSession() as db:
        admin = AdminUser(
            username="existing_admin",
            email="admin@rampart.local",
            password_hash=hash_password("AdminRealPassword2026!"),
            role=UserRole.ADMIN.value,
            is_active=True,
            full_name="Platform Admin",
        )
        db.add(admin)
        db.commit()

    with TestClient(app) as client:
        # Existing admin credentials still work and role remains ADMIN
        login_admin = client.post(
            "/api/v1/auth/login",
            json={"username": "existing_admin", "password": "AdminRealPassword2026!"},
        )
        assert login_admin.status_code == 200
        assert login_admin.json()["user"]["role"] == UserRole.ADMIN.value

        # Overwrite password did NOT replace admin password
        bad_login = client.post(
            "/api/v1/auth/login",
            json={"username": "existing_admin", "password": "AttemptOverwritePassword!"},
        )
        assert bad_login.status_code == 401

    # Explicit conflict check via helper
    with OpSession() as db:
        assert (
            bootstrap_demo_user(db, username="existing_admin", password="AttemptOverwritePassword!")
            == "skipped_conflict"
        )


def test_missing_env_vars_do_not_break_startup():
    app, _, _, OpSession, _, _ = _build_isolated_env(
        demo_username=None,
        demo_password=None,
    )
    with TestClient(app) as client:
        health = client.get("/api/v1/health")
        assert health.status_code == 200

    with OpSession() as db:
        users = db.execute(select(AdminUser)).scalars().all()
        assert users == []

    # CLI exits cleanly with non-zero code when env vars are missing
    assert bootstrap_demo_cli_main([]) == 2


def test_demo_user_permitted_reads_and_scenario_switching_isolated():
    app, _, demo_engine, OpSession, DemoSession, _ = _build_isolated_env()

    # Seed an operational rollout record to verify Demo Mode never mutates operational DB
    with OpSession() as db:
        db.add(_make_operational_rollout("op_prod_rollout_1", "prod_checkout_v2"))
        db.commit()

    with TestClient(app) as client:
        headers = _login_demo(client)

        # Permitted read-only endpoints in OPERATIONAL mode
        assert client.get("/api/v1/command-center/summary").status_code == 200
        assert client.get("/api/v1/rollouts/").status_code == 200
        assert client.get("/api/v1/rollouts/op_prod_rollout_1").status_code == 200
        assert client.get("/api/v1/chronicle/events").status_code == 200
        assert client.get("/api/v1/chronicle/integrity").status_code == 200
        assert client.get("/api/v1/documentation").status_code == 200
        assert client.get("/api/v1/demo/status").status_code == 200
        assert client.get("/api/v1/demo/scenarios").status_code == 200

        # Demo user CAN load and switch Demo Mode scenarios
        load_res = client.post("/api/v1/demo/scenarios/healthy_canary/load", headers=headers)
        assert load_res.status_code == 200, load_res.text
        assert load_res.json()["active"] is True
        assert load_res.json()["scenario_id"] == "healthy_canary"

        # Verify demo rollouts are served in Demo Mode (not operational rollout)
        demo_rollouts = client.get("/api/v1/rollouts/")
        assert demo_rollouts.status_code == 200
        ids = [r["rollout_id"] for r in demo_rollouts.json()]
        assert "op_prod_rollout_1" not in ids
        assert len(ids) >= 1

        # Explore Gate, Guard, and Chronicle on demo rollout
        primary_id = load_res.json()["active_scenario"]["primary_rollout_id"]
        assert client.get(f"/api/v1/rollouts/{primary_id}").status_code == 200
        assert client.get(f"/api/v1/rollouts/{primary_id}/gate/latest").status_code == 200
        assert client.get(f"/api/v1/rollouts/{primary_id}/guard/latest").status_code == 200
        assert client.get(f"/api/v1/rollouts/{primary_id}/timeline").status_code == 200
        assert client.get(f"/api/v1/rollouts/{primary_id}/lifecycle").status_code == 200
        assert client.get(f"/api/v1/rollouts/{primary_id}/investigations").status_code == 200
        assert client.get(f"/api/v1/rollouts/{primary_id}/flagsmith").status_code == 200
        assert client.get("/api/v1/chronicle/integrity").status_code == 200

        # Switch to another scenario
        switch_res = client.post("/api/v1/demo/scenarios/critical_incident/load", headers=headers)
        assert switch_res.status_code == 200
        assert switch_res.json()["scenario_id"] == "critical_incident"

        # Reset and exit Demo Mode
        reset_res = client.post("/api/v1/demo/reset", headers=headers)
        assert reset_res.status_code == 200
        assert reset_res.json()["scenario_id"] == "critical_incident"

        exit_res = client.post("/api/v1/demo/exit", headers=headers)
        assert exit_res.status_code == 200
        assert exit_res.json()["active"] is False

    # Operational rollout untouched; demo state persisted in demo_engine
    with OpSession() as db:
        op_rows = db.execute(select(RolloutRecord)).scalars().all()
        assert len(op_rows) == 1
        assert op_rows[0].rollout_id == "op_prod_rollout_1"
        assert op_rows[0].status == "ACTIVE"


def test_demo_user_blocked_from_admin_operator_and_integrations():
    app, _, _, OpSession, _, _ = _build_isolated_env()

    with OpSession() as db:
        db.add(_make_operational_rollout("op_prod_rollout_2", "payments_guard"))
        db.commit()

    with TestClient(app) as client:
        headers = _login_demo(client)

        # Public registration stays disabled (403)
        reg = client.post(
            "/api/v1/auth/register",
            json={
                "username": "new_user",
                "email": "new@example.com",
                "password": "StrongPassword123!",
                "confirm_password": "StrongPassword123!",
                "full_name": "New User",
            },
        )
        assert reg.status_code == 403

        # Demo user cannot change shared demo password
        pwd = client.post(
            "/api/v1/auth/password",
            json={
                "current_password": "JudgeDemoPass2026!",
                "new_password": "HijackedPassword2026!",
            },
            headers=headers,
        )
        assert pwd.status_code == 403

        # Admin-only user management blocked (403)
        assert client.get("/api/v1/users/").status_code == 403
        assert (
            client.post(
                "/api/v1/users/",
                json={"username": "evil", "password": "Password2026!", "role": "ADMIN"},
                headers=headers,
            ).status_code
            == 403
        )
        assert (
            client.patch(
                "/api/v1/users/1",
                json={"is_active": False},
                headers=headers,
            ).status_code
            == 403
        )

        # Operational rollout mutations blocked (403)
        assert (
            client.post(
                "/api/v1/rollouts/",
                json={
                    "feature_name": "rogue_flag",
                    "environment": "production",
                    "target_percentage": 50,
                },
                headers=headers,
            ).status_code
            == 403
        )
        assert (
            client.post(
                "/api/v1/rollouts/op_prod_rollout_2/lifecycle",
                json={"action": "PAUSE", "reason": "Unauthorized lifecycle change"},
                headers=headers,
            ).status_code
            == 403
        )
        assert (
            client.post(
                "/api/v1/rollouts/op_prod_rollout_2/investigations",
                json={"title": "Unauthorized investigation", "summary": "Blocked"},
                headers=headers,
            ).status_code
            == 403
        )
        assert (
            client.post(
                "/api/v1/rollouts/op_prod_rollout_2/gate/evaluate",
                json={},
                headers=headers,
            ).status_code
            == 403
        )
        assert (
            client.post(
                "/api/v1/rollouts/op_prod_rollout_2/guard/evaluate",
                json={},
                headers=headers,
            ).status_code
            == 403
        )
        assert (
            client.post(
                "/api/v1/investigations/inv_1/notes",
                json={"note": "Unauthorized operational note"},
                headers=headers,
            ).status_code
            == 403
        )

        # Live integration mutations blocked (403) both outside and inside Demo Mode
        assert (
            client.post(
                "/api/v1/integrations/flagsmith/connect",
                json={"api_url": "https://api.flagsmith.com", "master_api_key": "secret"},
                headers=headers,
            ).status_code
            == 403
        )
        assert (
            client.post(
                "/api/v1/integrations/flagsmith/snapshot",
                json={},
                headers=headers,
            ).status_code
            == 403
        )
        assert client.delete("/api/v1/integrations/flagsmith/", headers=headers).status_code == 403
        assert (
            client.post(
                "/api/v1/integrations/prometheus/connect",
                json={"base_url": "https://prometheus.example.com"},
                headers=headers,
            ).status_code
            == 403
        )
        assert client.delete("/api/v1/integrations/prometheus/", headers=headers).status_code == 403

        # Even after entering Demo Mode, live integration mutations remain blocked (403)
        assert client.post("/api/v1/demo/scenarios/healthy_canary/load", headers=headers).status_code == 200
        assert (
            client.post(
                "/api/v1/integrations/flagsmith/snapshot",
                json={},
                headers=headers,
            ).status_code
            == 403
        )
        # Clean up Demo Mode state so subsequent tests are unaffected
        assert client.post("/api/v1/demo/exit", headers=headers).status_code == 200
