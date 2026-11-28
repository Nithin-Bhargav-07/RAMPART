"""Comprehensive tests for RAMPART Phase 4: Gate, Prometheus and Guard Workflows."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.integrations.flagsmith.chronicle as flagsmith_chronicle_mod
import app.integrations.prometheus.chronicle as prometheus_chronicle_mod
from app.api.v1 import integrations_prometheus
from app.auth.models import AdminUser
from app.auth.security import create_session, hash_password
from app.config import get_settings
from app.database import Base, get_db
from app.integrations.flagsmith.crypto import decrypt_credential
from app.integrations.flagsmith.db_models import FlagsmithSnapshotRecord
from app.integrations.flagsmith.models import (
    FlagsmithConfigurationSnapshot,
    FlagsmithFeature,
    FlagsmithFeatureState,
    FlagsmithMultivariateAllocation,
    FlagsmithSnapshotCompleteness,
)
from app.integrations.prometheus.db_models import PrometheusIntegration
from app.main import create_app
from app.rollouts.db_models import GuardStateRecord, RolloutRecord
from app.services import gate_orchestrator, guard_orchestrator
from app.services.monitoring_worker import MonitoringWorker
from rampart.chronicle.models import EventType, EvidenceKind
from rampart.chronicle.repository import ChronicleRepository


# ── Test Client & Database Fixtures ──────────────────────────────────────────

@pytest.fixture
def test_app():
    """In-memory SQLite test database with admin authentication and clean mocks."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    flagsmith_chronicle_mod.SessionLocal = TestingSessionLocal
    prometheus_chronicle_mod.SessionLocal = TestingSessionLocal

    app = create_app()

    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db

    # Create admin user and session
    db = TestingSessionLocal()
    admin = AdminUser(
        username="admin_phase4",
        password_hash=hash_password("SuperSecurePassword123!"),
        role="ADMIN",
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)

    admin_session, raw_token = create_session(db, admin)
    db.close()

    settings = get_settings()
    client = TestClient(app)
    client.cookies.set(settings.SESSION_COOKIE_NAME, raw_token)
    client.headers["X-CSRF-Token"] = admin_session.csrf_token
    client.db_factory = TestingSessionLocal
    client.csrf_token = admin_session.csrf_token

    yield client

    app.dependency_overrides.clear()
    integrations_prometheus._custom_prometheus_client = None
    gate_orchestrator._custom_prometheus_client = None
    guard_orchestrator._custom_prometheus_client = None


# ── Helper to Seed a Trusted Snapshot ────────────────────────────────────────

def seed_trusted_snapshot(db_factory) -> str:
    """Helper to persist a trusted Flagsmith snapshot in the database."""
    now = datetime.now(timezone.utc)
    snap_id = f"snap-test-{uuid4()}"

    feat_multivariate = FlagsmithFeature(
        id=1, name="checkout_button", type="MULTIVARIATE", project=10
    )
    fs_multivariate = FlagsmithFeatureState(
        id=101,
        feature_id=1,
        feature_name="checkout_button",
        enabled=True,
        environment_id=20,
        multivariate_allocations=[
            FlagsmithMultivariateAllocation(
                multivariate_feature_option_id=1,
                percentage_allocation=50.0,
                option_key="green_button",
            )
        ],
    )

    feat_boolean = FlagsmithFeature(id=2, name="dark_mode", type="FLAG", project=10)
    fs_boolean = FlagsmithFeatureState(
        id=102, feature_id=2, feature_name="dark_mode", enabled=True, environment_id=20
    )

    snapshot_model = FlagsmithConfigurationSnapshot(
        project_id=10,
        project_name="Web Store",
        environment_id=20,
        environment_name="production",
        features=[feat_multivariate, feat_boolean],
        feature_states=[fs_multivariate, fs_boolean],
        fingerprint="a1b2c3d4e5f67890a1b2c3d4e5f67890a1b2c3d4e5f67890a1b2c3d4e5f67890",
        completeness=FlagsmithSnapshotCompleteness.COMPLETE,
        issues=[],
        source_origin="https://api.flagsmith.com/api/v1",
        retrieved_at=now,
    )

    db = db_factory()
    record = FlagsmithSnapshotRecord(
        snapshot_id=snap_id,
        project_id=10,
        project_name="Web Store",
        environment_id=20,
        environment_name="production",
        fingerprint=snapshot_model.fingerprint,
        completeness="COMPLETE",
        is_trusted=True,
        provenance="FLAGSMITH_LIVE",
        integration_id=1,
        features_count=2,
        feature_states_count=2,
        segments_count=0,
        feature_segments_count=0,
        issues=[],
        normalized_snapshot=snapshot_model.model_dump(mode="json"),
        retrieved_at=now,
        created_at=now,
    )
    db.add(record)
    db.commit()
    db.close()
    return snap_id


# ── 1. Prometheus Integration API Tests ──────────────────────────────────────

class TestPrometheusIntegrationAPI:
    def test_initial_status_unconfigured(self, test_app: TestClient) -> None:
        resp = test_app.get("/api/v1/integrations/prometheus/")
        assert resp.status_code == 200
        data = resp.json()
        assert data["is_configured"] is False
        assert data["status"] == "UNCONFIGURED"

    def test_connect_success_encrypts_credentials(self, test_app: TestClient) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/api/v1/query":
                return httpx.Response(
                    200,
                    json={
                        "status": "success",
                        "data": {
                            "resultType": "vector",
                            "result": [{"metric": {}, "value": [1700000000.0, "1"]}],
                        },
                    },
                )
            elif request.url.path == "/api/v1/label/__name__/values":
                return httpx.Response(
                    200,
                    json={
                        "status": "success",
                        "data": [
                            "rampart_feature_evaluations_total",
                            "rampart_feature_evaluation_duration_seconds_bucket",
                        ],
                    },
                )
            return httpx.Response(404)

        mock_client = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://prometheus.local")
        integrations_prometheus._custom_prometheus_client = mock_client
        gate_orchestrator._custom_prometheus_client = mock_client
        guard_orchestrator._custom_prometheus_client = mock_client

        conn_payload = {
            "api_url": "http://prometheus.local",
            "auth_type": "BASIC",
            "username": "prom_admin",
            "password": "SecretPrometheusPassword!",
            "verify_tls": True,
        }

        resp = test_app.post("/api/v1/integrations/prometheus/connect", json=conn_payload)
        assert resp.status_code == 200
        data = resp.json()
        assert data["is_configured"] is True
        assert data["status"] == "CONNECTED"
        assert data["auth_type"] == "BASIC"

        # Verify DB: credentials must be Fernet encrypted, never raw plaintext
        db = test_app.db_factory()
        integ = db.execute(select(PrometheusIntegration)).scalar_one()
        assert integ.encrypted_credentials is not None
        assert "SecretPrometheusPassword!" not in integ.encrypted_credentials
        assert integ.encrypted_credentials.startswith("gAAAAA")
        decrypted = json.loads(decrypt_credential(integ.encrypted_credentials))
        assert decrypted["password"] == "SecretPrometheusPassword!"
        db.close()

    def test_test_connection_endpoint(self, test_app: TestClient) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                json={"status": "success", "data": {"resultType": "vector", "result": [{"metric": {}, "value": [1700000000.0, "1"]}]}},
            )

        mock_client = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://prometheus.local")
        integrations_prometheus._custom_prometheus_client = mock_client

        test_app.post(
            "/api/v1/integrations/prometheus/connect",
            json={"api_url": "http://prometheus.local", "auth_type": "NONE"},
        )

        test_resp = test_app.post("/api/v1/integrations/prometheus/test")
        assert test_resp.status_code == 200
        test_data = test_resp.json()
        assert test_data["success"] is True
        assert test_data["stage"] == "COMPLETE"

    def test_list_metrics_endpoint(self, test_app: TestClient) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/api/v1/label/__name__/values":
                return httpx.Response(200, json={"status": "success", "data": ["metric_1", "metric_2"]})
            return httpx.Response(
                200,
                json={"status": "success", "data": {"resultType": "vector", "result": [{"metric": {}, "value": [1700000000.0, "1"]}]}},
            )

        mock_client = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://prometheus.local")
        integrations_prometheus._custom_prometheus_client = mock_client

        test_app.post("/api/v1/integrations/prometheus/connect", json={"api_url": "http://prometheus.local"})
        resp = test_app.get("/api/v1/integrations/prometheus/metrics")
        assert resp.status_code == 200
        assert resp.json() == ["metric_1", "metric_2"]

    def test_update_mappings_and_disconnect(self, test_app: TestClient) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                json={"status": "success", "data": {"resultType": "vector", "result": [{"metric": {}, "value": [1700000000.0, "1"]}]}},
            )

        mock_client = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://prometheus.local")
        integrations_prometheus._custom_prometheus_client = mock_client

        test_app.post("/api/v1/integrations/prometheus/connect", json={"api_url": "http://prometheus.local"})

        # Update mappings
        map_resp = test_app.put(
            "/api/v1/integrations/prometheus/mappings",
            json={"evaluations_metric": "custom_evals_total", "feature_label": "flag_id"},
        )
        assert map_resp.status_code == 200
        assert map_resp.json()["metric_mappings"]["evaluations_metric"] == "custom_evals_total"
        assert map_resp.json()["metric_mappings"]["feature_label"] == "flag_id"

        # Disconnect
        del_resp = test_app.delete("/api/v1/integrations/prometheus/")
        assert del_resp.status_code == 200

        status_resp = test_app.get("/api/v1/integrations/prometheus/")
        assert status_resp.json()["status"] == "UNCONFIGURED"


# ── 2. Rollout Lifecycle & Creation Tests ────────────────────────────────────

class TestRolloutLifecycleAPI:
    def test_create_rollout_from_trusted_snapshot_multivariate(self, test_app: TestClient) -> None:
        snap_id = seed_trusted_snapshot(test_app.db_factory)

        resp = test_app.post(
            "/api/v1/rollouts/",
            json={"snapshot_id": snap_id, "feature_name": "checkout_button"},
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["feature_name"] == "checkout_button"
        assert data["environment"] == "production"
        assert data["status"] == "DRAFT"
        assert data["is_experiment"] is True
        assert data["rollout_type"] == "MULTIVARIATE"
        assert data["control_variant"] == "control"
        assert "green_button" in data["treatment_variants"]

    def test_create_rollout_boolean_toggle_vs_canary(self, test_app: TestClient) -> None:
        snap_id = seed_trusted_snapshot(test_app.db_factory)

        # 1. Plain boolean toggle: is_experiment=False, rollout_type=BOOLEAN_TOGGLE
        resp_toggle = test_app.post(
            "/api/v1/rollouts/",
            json={"snapshot_id": snap_id, "feature_name": "dark_mode"},
        )
        assert resp_toggle.status_code == 201
        data_toggle = resp_toggle.json()
        assert data_toggle["is_experiment"] is False
        assert data_toggle["rollout_type"] == "BOOLEAN_TOGGLE"

        # 2. Canary override on boolean flag: is_experiment=True, rollout_type=CANARY
        resp_canary = test_app.post(
            "/api/v1/rollouts/",
            json={"snapshot_id": snap_id, "feature_name": "dark_mode", "canary_percentage": 10.0},
        )
        assert resp_canary.status_code == 201
        data_canary = resp_canary.json()
        assert data_canary["is_experiment"] is True
        assert data_canary["rollout_type"] == "CANARY"

        ctrl = next(a for a in data_canary["variant_allocations"] if a["variant"] == "control")
        trmt = next(a for a in data_canary["variant_allocations"] if a["variant"] == "treatment")
        assert ctrl["percentage"] == 90.0
        assert trmt["percentage"] == 10.0

    def test_create_rollout_unknown_snapshot_returns_404(self, test_app: TestClient) -> None:
        resp = test_app.post(
            "/api/v1/rollouts/",
            json={"snapshot_id": "non-existent-snap", "feature_name": "dark_mode"},
        )
        assert resp.status_code == 404

    def test_list_and_get_rollout(self, test_app: TestClient) -> None:
        snap_id = seed_trusted_snapshot(test_app.db_factory)
        create_resp = test_app.post(
            "/api/v1/rollouts/",
            json={"snapshot_id": snap_id, "feature_name": "checkout_button", "minimum_traffic_per_window": 200},
        )
        rollout_id = create_resp.json()["rollout_id"]

        list_resp = test_app.get("/api/v1/rollouts/")
        assert list_resp.status_code == 200
        assert any(r["rollout_id"] == rollout_id for r in list_resp.json())

        get_resp = test_app.get(f"/api/v1/rollouts/{rollout_id}")
        assert get_resp.status_code == 200
        assert get_resp.json()["rollout_id"] == rollout_id


# ── 3. Gate Operational Workflow Tests ───────────────────────────────────────

class TestGateOperationalWorkflow:
    def test_gate_evaluation_without_prometheus_returns_warning(self, test_app: TestClient) -> None:
        snap_id = seed_trusted_snapshot(test_app.db_factory)
        create_resp = test_app.post(
            "/api/v1/rollouts/",
            json={"snapshot_id": snap_id, "feature_name": "checkout_button", "minimum_traffic_per_window": 200},
        )
        rollout_id = create_resp.json()["rollout_id"]

        # Run Gate evaluation without Prometheus connected
        eval_resp = test_app.post(f"/api/v1/rollouts/{rollout_id}/gate/evaluate")
        assert eval_resp.status_code == 200
        gate_data = eval_resp.json()

        # Telemetry is unverified, so overall status should be WARNING
        assert gate_data["overall_status"] == "WARNING"
        assert gate_data["can_proceed"] is True
        assert len(gate_data["scenario_results"]) == 6

        # Check DB update
        latest_resp = test_app.get(f"/api/v1/rollouts/{rollout_id}/gate/latest")
        assert latest_resp.status_code == 200
        assert latest_resp.json()["overall_status"] == "WARNING"

        # Check rollout status transitioned to GATE_EVALUATED
        rollout = test_app.get(f"/api/v1/rollouts/{rollout_id}").json()
        assert rollout["status"] == "GATE_EVALUATED"

    def test_gate_events_are_recorded_as_simulated_evidence(self, test_app: TestClient) -> None:
        """Gate scenarios are deterministic simulations and must never be recorded as production evidence."""
        snap_id = seed_trusted_snapshot(test_app.db_factory)
        create_resp = test_app.post(
            "/api/v1/rollouts/",
            json={"snapshot_id": snap_id, "feature_name": "checkout_button", "minimum_traffic_per_window": 200},
        )
        rollout_id = create_resp.json()["rollout_id"]

        eval_resp = test_app.post(f"/api/v1/rollouts/{rollout_id}/gate/evaluate")
        assert eval_resp.status_code == 200

        repo = ChronicleRepository(session_factory=test_app.db_factory)
        events = repo.get_stream_events("production:checkout_button")
        gate_events = [
            e
            for e in events
            if e.event_type
            in (
                EventType.GATE_ASSESSMENT_CREATED,
                EventType.GATE_ASSESSMENT_READY,
                EventType.GATE_ASSESSMENT_WARNING,
                EventType.GATE_ASSESSMENT_BLOCKED,
            )
        ]
        assert gate_events, "Expected Gate assessment events in the Chronicle stream"
        for event in gate_events:
            assert event.evidence_kind == EvidenceKind.SIMULATED
            assert event.payload.get("is_simulated_evidence") is True

        created_event = next(
            e for e in gate_events if e.event_type == EventType.GATE_ASSESSMENT_CREATED
        )
        assert created_event.payload.get("is_simulation") is True

    def test_gate_evaluation_with_prometheus_available_returns_ready(self, test_app: TestClient) -> None:
        snap_id = seed_trusted_snapshot(test_app.db_factory)
        create_resp = test_app.post(
            "/api/v1/rollouts/",
            json={"snapshot_id": snap_id, "feature_name": "checkout_button", "minimum_traffic_per_window": 200},
        )
        rollout_id = create_resp.json()["rollout_id"]

        # Mock Prometheus returning the required metrics
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/api/v1/label/__name__/values":
                return httpx.Response(
                    200,
                    json={
                        "status": "success",
                        "data": [
                            "rampart_feature_evaluations_total",
                            "rampart_feature_evaluation_duration_seconds_bucket",
                        ],
                    },
                )
            return httpx.Response(
                200,
                json={"status": "success", "data": {"resultType": "vector", "result": [{"metric": {}, "value": [1700000000.0, "1"]}]}},
            )

        mock_client = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://prometheus.local")
        integrations_prometheus._custom_prometheus_client = mock_client
        gate_orchestrator._custom_prometheus_client = mock_client

        # Connect Prometheus
        test_app.post("/api/v1/integrations/prometheus/connect", json={"api_url": "http://prometheus.local"})

        # Evaluate Gate
        eval_resp = test_app.post(f"/api/v1/rollouts/{rollout_id}/gate/evaluate")
        assert eval_resp.status_code == 200
        gate_data = eval_resp.json()
        assert gate_data["overall_status"] == "READY"
        assert gate_data["can_proceed"] is True

        # Verify all 6 scenarios succeeded
        scenarios = gate_data["scenario_results"]
        assert len(scenarios) == 6
        assert all(s["passed"] for s in scenarios)


# ── 4. Guard Operational Workflow, State & Hysteresis Tests ──────────────────

class TestGuardOperationalWorkflow:
    def test_guard_evaluation_healthy_telemetry(self, test_app: TestClient) -> None:
        snap_id = seed_trusted_snapshot(test_app.db_factory)
        create_resp = test_app.post(
            "/api/v1/rollouts/",
            json={"snapshot_id": snap_id, "feature_name": "checkout_button", "minimum_traffic_per_window": 200},
        )
        rollout_id = create_resp.json()["rollout_id"]

        now = datetime.now(timezone.utc)
        def handler(request: httpx.Request) -> httpx.Response:
            q = request.url.params.get("query", "")
            ts = now.timestamp()
            if "requests_total" in q or "evaluations_total" in q:
                if 'outcome="http_error"' in q or 'outcome="error"' in q:
                    return httpx.Response(200, json={"status": "success", "data": {"resultType": "vector", "result": []}})
                return httpx.Response(200, json={"status": "success", "data": {"resultType": "vector", "result": [{"metric": {}, "value": [ts, "300"]}]}})
            elif "duration_seconds_bucket" in q:
                return httpx.Response(200, json={"status": "success", "data": {"resultType": "vector", "result": [{"metric": {}, "value": [ts, "0.035"]}]}})
            return httpx.Response(200, json={"status": "success", "data": {"resultType": "vector", "result": [{"metric": {}, "value": [ts, "1"]}]}})

        mock_client = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://prometheus.local")
        integrations_prometheus._custom_prometheus_client = mock_client
        guard_orchestrator._custom_prometheus_client = mock_client

        test_app.post("/api/v1/integrations/prometheus/connect", json={"api_url": "http://prometheus.local"})

        w_start = now - timedelta(minutes=5)
        w_end = now
        eval_resp = test_app.post(
            f"/api/v1/rollouts/{rollout_id}/guard/evaluate",
            json={"window_start": w_start.isoformat(), "window_end": w_end.isoformat()},
        )
        assert eval_resp.status_code == 200
        res = eval_resp.json()
        assert res["assessment"]["overall_status"] == "HEALTHY"
        assert res["assessment"]["recommendation"] == "CONTINUE"
        assert res["state"]["consecutive_breaches"] == 0

        # Check DB persistence
        db = test_app.db_factory()
        state_rec = db.execute(select(GuardStateRecord).where(GuardStateRecord.rollout_id == rollout_id)).scalar_one()
        assert state_rec.current_status == "HEALTHY"
        assert state_rec.consecutive_breaches == 0
        db.close()

    def test_duplicate_window_rejected_with_409(self, test_app: TestClient) -> None:
        snap_id = seed_trusted_snapshot(test_app.db_factory)
        create_resp = test_app.post(
            "/api/v1/rollouts/",
            json={"snapshot_id": snap_id, "feature_name": "checkout_button", "minimum_traffic_per_window": 200},
        )
        rollout_id = create_resp.json()["rollout_id"]

        now = datetime.now(timezone.utc)
        def handler(request: httpx.Request) -> httpx.Response:
            q = request.url.params.get("query", "")
            if q == "1":
                return httpx.Response(200, json={"status": "success", "data": {"resultType": "vector", "result": [{"metric": {}, "value": [now.timestamp(), "1"]}]}})
            return httpx.Response(200, json={"status": "success", "data": {"resultType": "vector", "result": [{"metric": {}, "value": [now.timestamp(), "200"]}]}})

        mock_client = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://prometheus.local")
        integrations_prometheus._custom_prometheus_client = mock_client
        guard_orchestrator._custom_prometheus_client = mock_client

        test_app.post("/api/v1/integrations/prometheus/connect", json={"api_url": "http://prometheus.local"})

        w_start = now - timedelta(minutes=5)
        w_end = now
        # First evaluation succeeds
        resp1 = test_app.post(
            f"/api/v1/rollouts/{rollout_id}/guard/evaluate",
            json={"window_start": w_start.isoformat(), "window_end": w_end.isoformat()},
        )
        assert resp1.status_code == 200

        # Exact same window resubmitted -> 409 Conflict
        resp2 = test_app.post(
            f"/api/v1/rollouts/{rollout_id}/guard/evaluate",
            json={"window_start": w_start.isoformat(), "window_end": w_end.isoformat()},
        )
        assert resp2.status_code == 409
        assert "already been processed" in resp2.json()["detail"].lower()

    def test_consecutive_breaches_and_hysteresis_tracking(self, test_app: TestClient) -> None:
        """Verify that state persists across windows, tracking consecutive breaches and escalation."""
        snap_id = seed_trusted_snapshot(test_app.db_factory)
        create_resp = test_app.post(
            "/api/v1/rollouts/",
            json={"snapshot_id": snap_id, "feature_name": "checkout_button", "minimum_traffic_per_window": 200},
        )
        rollout_id = create_resp.json()["rollout_id"]

        # Window 1: High error rate (30 errors out of 100 samples in treatment = 30%)
        # Policy default is 5% threshold
        now = datetime.now(timezone.utc)
        t0 = now - timedelta(minutes=4)
        t1 = now - timedelta(minutes=2)
        t2 = now

        current_trt_errors = 30
        now_ts = now.timestamp()

        def handler(request: httpx.Request) -> httpx.Response:
            q = request.url.params.get("query", "")
            if 'outcome="http_error"' in q or 'outcome="error"' in q:
                if 'variant="green_button"' in q:
                    return httpx.Response(200, json={"status": "success", "data": {"resultType": "vector", "result": [{"metric": {}, "value": [now_ts, str(current_trt_errors)]}]}})
                return httpx.Response(200, json={"status": "success", "data": {"resultType": "vector", "result": []}})
            elif "requests_total" in q or "evaluations_total" in q:
                return httpx.Response(200, json={"status": "success", "data": {"resultType": "vector", "result": [{"metric": {}, "value": [now_ts, "100"]}]}})
            elif "duration_seconds_bucket" in q:
                return httpx.Response(200, json={"status": "success", "data": {"resultType": "vector", "result": [{"metric": {}, "value": [now_ts, "0.020"]}]}})
            return httpx.Response(200, json={"status": "success", "data": {"resultType": "vector", "result": [{"metric": {}, "value": [now_ts, "1"]}]}})

        mock_client = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://prometheus.local")
        integrations_prometheus._custom_prometheus_client = mock_client
        guard_orchestrator._custom_prometheus_client = mock_client

        test_app.post("/api/v1/integrations/prometheus/connect", json={"api_url": "http://prometheus.local"})

        # Evaluate Window 1
        resp_w1 = test_app.post(
            f"/api/v1/rollouts/{rollout_id}/guard/evaluate",
            json={"window_start": t0.isoformat(), "window_end": t1.isoformat()},
        )
        assert resp_w1.status_code == 200
        w1_data = resp_w1.json()
        assert w1_data["assessment"]["overall_status"] in ("AT_RISK", "CRITICAL")
        assert w1_data["state"]["consecutive_breaches"] == 1

        # Evaluate Window 2 (second consecutive breach)
        resp_w2 = test_app.post(
            f"/api/v1/rollouts/{rollout_id}/guard/evaluate",
            json={"window_start": t1.isoformat(), "window_end": t2.isoformat()},
        )
        assert resp_w2.status_code == 200
        w2_data = resp_w2.json()
        assert w2_data["state"]["consecutive_breaches"] == 2
        # After 2 consecutive breaches, policy escalates recommendation
        assert w2_data["assessment"]["recommendation"] in ("PAUSE_ROLLOUT", "ROLLBACK_RECOMMENDED")


# ── 5. Rollout Timeline & Chronicle Linkage Tests ────────────────────────────

class TestRolloutTimelineAndChronicle:
    def test_rollout_timeline_audit_trail(self, test_app: TestClient) -> None:
        snap_id = seed_trusted_snapshot(test_app.db_factory)
        create_resp = test_app.post(
            "/api/v1/rollouts/",
            json={"snapshot_id": snap_id, "feature_name": "checkout_button", "minimum_traffic_per_window": 200},
        )
        rollout_id = create_resp.json()["rollout_id"]

        # Run Gate
        test_app.post(f"/api/v1/rollouts/{rollout_id}/gate/evaluate")

        # Query Timeline
        tl_resp = test_app.get(f"/api/v1/rollouts/{rollout_id}/timeline")
        assert tl_resp.status_code == 200
        events = tl_resp.json()
        assert len(events) >= 2

        event_types = [e["event_type"] for e in events]
        assert "ROLLOUT_CREATED" in event_types
        assert "GATE_ASSESSMENT_CREATED" in event_types
        assert all("event_hash" in e for e in events)


# ── 6. Background Monitoring Worker Tests ────────────────────────────────────

class TestBackgroundMonitoringWorker:
    def test_worker_lifecycle_and_single_rollout_evaluation(self, test_app: TestClient) -> None:
        snap_id = seed_trusted_snapshot(test_app.db_factory)
        create_resp = test_app.post(
            "/api/v1/rollouts/",
            json={"snapshot_id": snap_id, "feature_name": "checkout_button", "minimum_traffic_per_window": 200},
        )
        rollout_id = create_resp.json()["rollout_id"]

        # Set rollout status to ACTIVE in database
        db = test_app.db_factory()
        rec = db.execute(select(RolloutRecord).where(RolloutRecord.rollout_id == rollout_id)).scalar_one()
        rec.status = "ACTIVE"
        db.commit()
        db.close()

        # Connect Prometheus
        def handler(request: httpx.Request) -> httpx.Response:
            q = request.url.params.get("query", "")
            if q == "1":
                return httpx.Response(200, json={"status": "success", "data": {"resultType": "vector", "result": [{"metric": {}, "value": [1700000000.0, "1"]}]}})
            return httpx.Response(
                200,
                json={"status": "success", "data": {"resultType": "vector", "result": [{"metric": {}, "value": [1700000000.0, "150"]}]}},
            )

        mock_client = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://prometheus.local")
        integrations_prometheus._custom_prometheus_client = mock_client
        guard_orchestrator._custom_prometheus_client = mock_client

        test_app.post("/api/v1/integrations/prometheus/connect", json={"api_url": "http://prometheus.local"})

        # Initialize and test worker single run
        worker = MonitoringWorker(
            settings=get_settings(),
            poll_interval_seconds=1.0,
            session_factory=test_app.db_factory,
        )
        worker.run_once()

        # Verify evaluation occurred and state was created
        db = test_app.db_factory()
        state = db.execute(select(GuardStateRecord).where(GuardStateRecord.rollout_id == rollout_id)).scalar_one_or_none()
        assert state is not None
        assert state.current_status in ("HEALTHY", "AT_RISK", "CRITICAL", "INSUFFICIENT_EVIDENCE")
        db.close()

        # Test worker thread start and stop
        worker.start()
        assert worker._thread is not None and worker._thread.is_alive()
        worker.stop()
        assert worker._thread is None
