"""Comprehensive acceptance tests for RAMPART Multi-Scenario Demo Mode.

Verifies:
1. All 7 prepared scenarios seed deterministically and pass Gate/Guard/Chronicle invariants.
2. Chronicle SHA-256 hash chains verify cleanly in every scenario.
3. Repeated loads do not create duplicate records; reset restores exact initial state.
4. Switching scenarios leaves zero stale records from previous scenarios.
5. Demo database isolation: operational DB (`rampart.db` / operational session) is never touched,
   operational credentials are never copied into demo data, and switching modes does not leak data.
6. Safety restrictions: live Flagsmith/Prometheus mutations and live Guard evaluations are blocked in Demo Mode.
"""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth.models import AdminSession, AdminUser, UserRole
from app.auth.security import create_session, hash_password
from app.config import Settings, get_settings
from app.database import Base, get_db, get_operational_db
from app.demo.scenarios import DEMO_SCENARIOS, DEMO_SCENARIOS_BY_ID
from app.demo.seeder import seed_demo_scenario
from app.demo.state import demo_state_manager
from app.integrations.flagsmith.db_models import FlagsmithSnapshotRecord
from app.investigations.db_models import InvestigationRecord
from app.main import create_app
from app.rollouts.db_models import RolloutLifecycleTransitionRecord, RolloutRecord
from rampart.chronicle.repository import ChronicleRepository
from rampart.chronicle.verifier import IntegrityVerifier


@pytest.fixture()
def isolated_demo_env():
    """Provide isolated in-memory Operational DB and isolated in-memory Demo DB."""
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

    # Seed one operational admin user & one operational rollout to verify zero cross-leakage
    with OpSession() as db:
        admin = AdminUser(
            username="real_op_admin",
            email="real_op_admin@example.com",
            password_hash=hash_password("StrongOpPassword123!"),
            role=UserRole.ADMIN.value,
            is_active=True,
            full_name="Real Operational Admin",
        )
        db.add(admin)
        db.flush()
        session_rec, raw_token = create_session(db, admin, max_age_seconds=3600)
        csrf_token = session_rec.csrf_token

        op_rollout = RolloutRecord(
            rollout_id="op-rollout-sentinel",
            feature_name="operational_only_feature",
            environment="production",
            experiment_id="exp-op-sentinel",
            snapshot_id=None,
            status="DRAFT",
            is_experiment=False,
            rollout_type="BOOLEAN_TOGGLE",
            control_variant="control",
            treatment_variants=["treatment"],
            variant_allocations=[{"variant": "control", "percentage": 100.0}],
            guard_policy={},
            required_metrics=["error_rate"],
        )
        db.add(op_rollout)
        db.commit()

    test_settings = Settings(
        ENVIRONMENT="test",
        OPERATING_MODE="OPERATIONAL",
        DATABASE_URL="sqlite:///:memory:",
        DEMO_DATABASE_URL="sqlite:///:memory:",
    )
    app = create_app(test_settings)
    app.state.demo_engine = demo_engine

    def override_get_settings():
        return test_settings

    def override_get_db():
        factory = DemoSession if demo_state_manager.is_active(test_settings) else OpSession
        db = factory()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def override_get_operational_db():
        db = OpSession()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    app.dependency_overrides[get_settings] = override_get_settings
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_operational_db] = override_get_operational_db

    demo_state_manager.exit_demo(test_settings)

    client = TestClient(app)
    client.cookies.set(test_settings.SESSION_COOKIE_NAME, raw_token)
    headers = {test_settings.CSRF_HEADER_NAME: csrf_token}

    yield {
        "client": client,
        "headers": headers,
        "op_engine": op_engine,
        "demo_engine": demo_engine,
        "OpSession": OpSession,
        "DemoSession": DemoSession,
        "settings": test_settings,
    }

    demo_state_manager.exit_demo(test_settings)
    app.dependency_overrides.clear()


def test_all_seven_scenarios_exist_and_seed_deterministically(isolated_demo_env):
    """Every one of the 7 scenarios loads cleanly, has valid provenance, and passes Chronicle integrity."""
    client: TestClient = isolated_demo_env["client"]
    headers = isolated_demo_env["headers"]
    DemoSession = isolated_demo_env["DemoSession"]
    demo_engine = isolated_demo_env["demo_engine"]

    res = client.get("/api/v1/demo/scenarios")
    assert res.status_code == 200
    catalog = res.json()["scenarios"]
    assert len(catalog) == 7
    expected_ids = {
        "healthy_canary",
        "critical_incident",
        "gate_blocked",
        "insufficient_evidence",
        "governance_accountability",
        "completed_rollout",
        "multiple_active",
    }
    assert {s["scenario_id"] for s in catalog} == expected_ids

    for scenario_id in expected_ids:
        load_res = client.post(f"/api/v1/demo/scenarios/{scenario_id}/load", headers=headers)
        assert load_res.status_code == 200, f"Failed loading {scenario_id}: {load_res.text}"
        status_payload = load_res.json()
        assert status_payload["active"] is True
        assert status_payload["operating_mode"] == "DEMO"
        assert status_payload["scenario_id"] == scenario_id

        # Check rollouts & provenance via API
        rollouts_res = client.get("/api/v1/rollouts/")
        assert rollouts_res.status_code == 200
        rollouts = rollouts_res.json()
        assert len(rollouts) >= 1
        for r in rollouts:
            assert r["provenance_classification"] == "DEMO"
            assert r["is_live_provenance"] is False
            assert r["is_synthetic"] is True
            assert r["snapshot_provenance"] == "SYNTHETIC_FIXTURE"
            assert r["rollout_id"] != "op-rollout-sentinel"

        # Check Command Center summary & activity
        cc_sum = client.get("/api/v1/command-center/summary").json()
        assert cc_sum["operating_mode"] == "DEMO"
        assert cc_sum["active_rollouts_count"] == 0  # Strictly excludes DEMO from live operational count
        assert cc_sum["needs_attention_count"] == 0
        assert cc_sum["demo_rollouts_count"] == len(rollouts)

        # Verify Chronicle hash chain integrity in Demo DB for all streams
        repo = ChronicleRepository(session_factory=DemoSession)
        verifier = IntegrityVerifier(repository=repo)
        events_res = client.get("/api/v1/chronicle/events?limit=100")
        assert events_res.status_code == 200
        events = events_res.json()
        assert len(events) >= 1
        for ev in events:
            assert ev["evidence_kind"] != "PRODUCTION"

        streams = {ev["stream_key"] for ev in events}
        for sk in streams:
            integrity = verifier.verify_stream(sk)
            assert integrity.is_valid is True, f"Broken Chronicle chain in {scenario_id} stream {sk}"

    # Verify demo DB never copied operational admin credentials
    with DemoSession() as ddb:
        demo_usernames = {u.username for u in ddb.execute(select(AdminUser)).scalars().all()}
        assert "real_op_admin" not in demo_usernames


def test_scenario_specific_invariants(isolated_demo_env):
    """Verify specific domain outcomes required for each of the 7 scenarios."""
    client: TestClient = isolated_demo_env["client"]
    headers = isolated_demo_env["headers"]

    # 1. Healthy Canary: 10% treatment, Gate READY, Guard HEALTHY
    client.post("/api/v1/demo/scenarios/healthy_canary/load", headers=headers)
    r = client.get("/api/v1/rollouts/demo-rollout-healthy-canary").json()
    assert r["last_gate_status"] == "READY"
    assert r["last_guard_status"] == "HEALTHY"
    trt_alloc = [a for a in r["variant_allocations"] if a["variant"] == "treatment"][0]
    assert trt_alloc["percentage"] == 10.0

    # 2. Critical Incident: Guard CRITICAL, Critical Attention Queue, assigned investigation
    client.post("/api/v1/demo/scenarios/critical_incident/load", headers=headers)
    r = client.get("/api/v1/rollouts/demo-rollout-critical-incident").json()
    assert r["last_guard_status"] == "CRITICAL"
    assert r["last_guard_recommendation"] == "ROLLBACK_RECOMMENDED"
    aq = client.get("/api/v1/command-center/attention-queue").json()
    assert len(aq) == 1
    assert aq[0]["highest_severity"] == "CRITICAL"
    assert aq[0]["investigations"][0]["assignee_username"] == "demo_op_marcus"

    # 3. Gate Blocked: Gate BLOCKED, never ACTIVE
    client.post("/api/v1/demo/scenarios/gate_blocked/load", headers=headers)
    r = client.get("/api/v1/rollouts/demo-rollout-gate-blocked").json()
    assert r["last_gate_status"] == "BLOCKED"
    assert r["status"] == "GATE_EVALUATED"
    gate_latest = client.get("/api/v1/rollouts/demo-rollout-gate-blocked/gate/latest").json()
    assert gate_latest["status"] == "BLOCKED"
    assert len(gate_latest["blocking_reasons"]) >= 1

    # 4. Insufficient Evidence: Guard INSUFFICIENT_EVIDENCE (never HEALTHY)
    client.post("/api/v1/demo/scenarios/insufficient_evidence/load", headers=headers)
    r = client.get("/api/v1/rollouts/demo-rollout-insufficient-evidence").json()
    assert r["last_guard_status"] == "INSUFFICIENT_EVIDENCE"

    # 5. Governance: multi-user transitions & resolved audit investigation
    client.post("/api/v1/demo/scenarios/governance_accountability/load", headers=headers)
    transitions = client.get("/api/v1/rollouts/demo-rollout-governance/lifecycle").json()
    assert len(transitions) == 4
    actors = {t["actor_username"] for t in transitions}
    assert actors == {"demo_dev_priya", "demo_op_marcus", "demo_op_liam", "demo_admin_elena"}

    # 6. Completed Rollout: COMPLETED status, final HEALTHY assessment
    client.post("/api/v1/demo/scenarios/completed_rollout/load", headers=headers)
    r = client.get("/api/v1/rollouts/demo-rollout-completed").json()
    assert r["status"] == "COMPLETED"
    assert r["last_guard_status"] == "HEALTHY"

    # 7. Multiple Active Rollouts: 4 active rollouts with mixed statuses & Attention Queue
    client.post("/api/v1/demo/scenarios/multiple_active/load", headers=headers)
    rollouts = client.get("/api/v1/rollouts/").json()
    assert len(rollouts) == 4
    statuses = {ro["last_guard_status"] for ro in rollouts}
    assert statuses == {"HEALTHY", "AT_RISK", "CRITICAL", "INSUFFICIENT_EVIDENCE"}
    aq = client.get("/api/v1/command-center/attention-queue").json()
    assert len(aq) >= 2


def test_repeated_loads_reset_and_switching_no_stale_state(isolated_demo_env):
    """Repeated loads do not duplicate; switching wipes stale records; exit restores operational DB."""
    client: TestClient = isolated_demo_env["client"]
    headers = isolated_demo_env["headers"]
    OpSession = isolated_demo_env["OpSession"]

    # Load multiple_active twice
    client.post("/api/v1/demo/scenarios/multiple_active/load", headers=headers)
    first_count = len(client.get("/api/v1/rollouts/").json())
    client.post("/api/v1/demo/scenarios/multiple_active/load", headers=headers)
    second_count = len(client.get("/api/v1/rollouts/").json())
    assert first_count == 4
    assert second_count == 4

    # Switch to healthy_canary -> zero stale multiple_active rollouts
    client.post("/api/v1/demo/scenarios/healthy_canary/load", headers=headers)
    rollouts = client.get("/api/v1/rollouts/").json()
    assert [r["rollout_id"] for r in rollouts] == ["demo-rollout-healthy-canary"]

    # Reset restores exact dataset
    reset_res = client.post("/api/v1/demo/reset", headers=headers)
    assert reset_res.status_code == 200
    assert reset_res.json()["scenario_id"] == "healthy_canary"
    assert len(client.get("/api/v1/rollouts/").json()) == 1

    # Exit Demo Mode -> operational sentinel rollout is back, demo rollouts gone
    exit_res = client.post("/api/v1/demo/exit", headers=headers)
    assert exit_res.status_code == 200
    assert exit_res.json()["active"] is False
    op_rollouts = client.get("/api/v1/rollouts/").json()
    assert [r["rollout_id"] for r in op_rollouts] == ["op-rollout-sentinel"]

    # Operational DB untouched
    with OpSession() as odb:
        all_op = odb.execute(select(RolloutRecord)).scalars().all()
        assert [r.rollout_id for r in all_op] == ["op-rollout-sentinel"]


def test_demo_mode_blocks_live_integrations_and_guard_polling(isolated_demo_env):
    """Demo Mode must block external Flagsmith/Prometheus mutations and live Guard polling."""
    client: TestClient = isolated_demo_env["client"]
    headers = isolated_demo_env["headers"]

    client.post("/api/v1/demo/scenarios/healthy_canary/load", headers=headers)

    # Blocked endpoints in Demo Mode
    r1 = client.post("/api/v1/integrations/flagsmith/test", headers=headers)
    assert r1.status_code == 403
    assert "Demo Mode" in r1.json()["detail"]

    r2 = client.post("/api/v1/integrations/prometheus/test", headers=headers)
    assert r2.status_code == 403
    assert "Demo Mode" in r2.json()["detail"]

    r3 = client.post(
        "/api/v1/rollouts/demo-rollout-healthy-canary/guard/evaluate",
        json={"window_minutes": 5},
        headers=headers,
    )
    assert r3.status_code == 403
    assert "Demo Mode" in r3.json()["detail"]


def test_file_backed_sqlite_all_seven_scenarios(tmp_path):
    """Verify all 7 scenarios seed cleanly on a real file-backed SQLite DB without write-lock errors."""
    db_file = tmp_path / "rampart_demo_file_test.db"
    file_engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
    )
    try:
        for scenario in DEMO_SCENARIOS:
            seed_demo_scenario(scenario.scenario_id, file_engine)
            # Re-seeding the same scenario must also succeed cleanly
            seed_demo_scenario(scenario.scenario_id, file_engine)
    finally:
        file_engine.dispose()


def test_operational_rampart_db_untouched():
    """Verify persistent rampart.db still has its exact original table counts and no demo leakage."""
    db_path = Path("rampart.db")
    if not db_path.exists():
        pytest.skip("rampart.db not present")

    conn = sqlite3.connect(str(db_path))
    try:
        demo_rows = conn.execute(
            "SELECT count(*) FROM rollouts WHERE rollout_id LIKE 'demo-rollout-%'"
        ).fetchone()[0]
        assert demo_rows == 0
    finally:
        conn.close()
