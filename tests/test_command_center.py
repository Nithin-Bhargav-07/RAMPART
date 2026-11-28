"""Tests for RAMPART Command Center backend APIs and aggregation services."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.integrations.flagsmith.chronicle as flagsmith_chronicle_mod
import app.integrations.prometheus.chronicle as prometheus_chronicle_mod
from app.auth.models import AdminUser, UserRole
from app.auth.security import create_session, hash_password
from app.config import get_settings
from app.database import Base, get_db
from app.integrations.flagsmith.db_models import FlagsmithIntegration, FlagsmithSnapshotRecord
from app.integrations.flagsmith.models import (
    FlagsmithConfigurationSnapshot,
    FlagsmithFeature,
    FlagsmithFeatureState,
    FlagsmithSnapshotCompleteness,
)
from app.integrations.prometheus.db_models import PrometheusIntegration
from app.investigations.db_models import InvestigationRecord
from app.main import create_app
from app.rollouts.db_models import RolloutRecord
from rampart.chronicle.models import EventType, EvidenceKind
from rampart.chronicle.repository import ChronicleRepository


@pytest.fixture
def cc_env():
    """Isolated test environment for Command Center API testing."""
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

    db = TestingSessionLocal()
    admin = AdminUser(
        username="admin_cc",
        password_hash=hash_password("AdminPass2026!"),
        role=UserRole.ADMIN.value,
        is_active=True,
    )
    operator = AdminUser(
        username="operator_cc",
        password_hash=hash_password("OperatorPass2026!"),
        role=UserRole.OPERATOR.value,
        is_active=True,
    )
    developer = AdminUser(
        username="developer_cc",
        password_hash=hash_password("DeveloperPass2026!"),
        role=UserRole.DEVELOPER.value,
        is_active=True,
    )
    db.add_all([admin, operator, developer])
    db.commit()

    admin_session, admin_token = create_session(db, admin)
    operator_session, operator_token = create_session(db, operator)
    developer_session, developer_token = create_session(db, developer)
    db.close()

    settings = get_settings()

    class TestEnvironment:
        def __init__(self):
            self.client = TestClient(app)
            self.db_factory = TestingSessionLocal
            self.settings = settings
            self.admin_auth = {
                "cookie": (settings.SESSION_COOKIE_NAME, admin_token),
                "csrf": admin_session.csrf_token,
            }
            self.operator_auth = {
                "cookie": (settings.SESSION_COOKIE_NAME, operator_token),
                "csrf": operator_session.csrf_token,
            }
            self.developer_auth = {
                "cookie": (settings.SESSION_COOKIE_NAME, developer_token),
                "csrf": developer_session.csrf_token,
            }

        def set_user(self, role: str):
            self.client.cookies.clear()
            if role == "ADMIN":
                self.client.cookies.set(*self.admin_auth["cookie"])
                self.client.headers["X-CSRF-Token"] = self.admin_auth["csrf"]
            elif role == "OPERATOR":
                self.client.cookies.set(*self.operator_auth["cookie"])
                self.client.headers["X-CSRF-Token"] = self.operator_auth["csrf"]
            elif role == "DEVELOPER":
                self.client.cookies.set(*self.developer_auth["cookie"])
                self.client.headers["X-CSRF-Token"] = self.developer_auth["csrf"]
            elif role == "ANONYMOUS":
                self.client.headers.pop("X-CSRF-Token", None)

    env = TestEnvironment()
    env.set_user("ADMIN")
    yield env

    app.dependency_overrides.clear()


def seed_test_data(env):
    """Seed sample rollouts, investigations, integrations, and chronicle events."""
    db = env.db_factory()
    now = datetime.now(timezone.utc)

    # 1. Flagsmith Integration & Snapshot
    snap_id = f"snap-{uuid4()}"
    fs_int = FlagsmithIntegration(
        api_url="https://api.flagsmith.com/api/v1",
        encrypted_master_api_key="enc_key",
        master_api_key_last_four="1234",
        status="CONNECTED",
        selected_project_name="E-Commerce",
        selected_environment_name="production",
        last_successful_connection_at=now,
    )
    db.add(fs_int)

    fs_model = FlagsmithConfigurationSnapshot(
        project_id=1,
        project_name="E-Commerce",
        environment_id=1,
        environment_name="production",
        features=[FlagsmithFeature(id=1, name="checkout_flow", type="FLAG", project=1)],
        feature_states=[FlagsmithFeatureState(id=1, feature_id=1, feature_name="checkout_flow", enabled=True, environment_id=1)],
        fingerprint="a" * 64,
        completeness=FlagsmithSnapshotCompleteness.COMPLETE,
        issues=[],
        source_origin="https://api.flagsmith.com/api/v1",
        retrieved_at=now,
    )
    snap_rec = FlagsmithSnapshotRecord(
        snapshot_id=snap_id,
        project_id=1,
        project_name="E-Commerce",
        environment_id=1,
        environment_name="production",
        fingerprint=fs_model.fingerprint,
        completeness="COMPLETE",
        is_trusted=True,
        provenance="FLAGSMITH_LIVE",
        integration_id=1,
        features_count=1,
        feature_states_count=1,
        segments_count=0,
        feature_segments_count=0,
        issues=[],
        normalized_snapshot=fs_model.model_dump(mode="json"),
        retrieved_at=now,
        created_at=now,
    )
    db.add(snap_rec)

    # 2. Prometheus Integration
    prom_int = PrometheusIntegration(
        api_url="http://prometheus:9090",
        status="CONNECTED",
        metric_mappings={"error_rate": "sum(rate(http_errors[5m]))"},
        last_connection_test_success=True,
        last_successful_connection_at=now,
    )
    db.add(prom_int)

    # 3. Rollout 1: Active with Critical Breach
    r1 = RolloutRecord(
        rollout_id="rollout-cc-1",
        feature_name="checkout_flow",
        environment="production",
        experiment_id="exp-1",
        snapshot_id=snap_id,
        status="ACTIVE",
        is_experiment=True,
        rollout_type="CANARY",
        control_variant="control",
        treatment_variants=["treatment"],
        variant_allocations=[{"variant": "control", "percentage": 90.0}, {"variant": "treatment", "percentage": 10.0}],
        required_metrics=["http_error_rate"],
        guard_policy={"rules": []},
        minimum_traffic_per_window=100,
        config_version="1.0",
        config_fingerprint="f" * 64,
        last_guard_status="CRITICAL",
        last_guard_recommendation="ROLLBACK",
        last_guard_assessment={
            "overall_status": "CRITICAL",
            "recommendation": "ROLLBACK",
            "evidence_quality": "HIGH",
            "evidence_freshness_seconds": 12.0,
            "window_start": (now - timedelta(minutes=5)).isoformat(),
            "window_end": now.isoformat(),
            "control_value": 0.01,
            "treatment_value": 0.09,
            "absolute_difference": 0.08,
            "relative_difference": 8.0,
            "sample_count_control": 2000,
            "sample_count_treatment": 220,
            "rule_results": [
                {
                    "rule_id": "err_rate_crit",
                    "metric_name": "http_error_rate",
                    "observed_value": 0.09,
                    "threshold": 0.05,
                    "breached": True,
                    "status": "CRITICAL",
                }
            ],
        },
        created_at=now - timedelta(hours=2),
        updated_at=now,
    )
    db.add(r1)

    # Investigation for Rollout 1 (Unresolved Critical)
    inv1 = InvestigationRecord(
        investigation_id="inv-cc-1",
        rollout_id="rollout-cc-1",
        finding_key="guard:http_error_rate:err_rate_crit",
        title="High Error Rate in Checkout",
        description="Checkout error rate surged to 9% in treatment.",
        severity="CRITICAL",
        status="OPEN",
        occurrence_count=3,
        evaluation_history=[{"obs": 0.09}],
        first_seen_at=now - timedelta(minutes=30),
        last_seen_at=now,
        created_at=now - timedelta(minutes=30),
        updated_at=now,
    )
    db.add(inv1)

    # 4. Rollout 2: Active Healthy
    r2 = RolloutRecord(
        rollout_id="rollout-cc-2",
        feature_name="dark_mode",
        environment="production",
        experiment_id="exp-2",
        snapshot_id=snap_id,
        status="ACTIVE",
        is_experiment=False,
        rollout_type="BOOLEAN_TOGGLE",
        control_variant="false",
        treatment_variants=["true"],
        variant_allocations=[{"variant": "enabled", "percentage": 100.0}],
        required_metrics=["ui_render_time"],
        guard_policy={"rules": []},
        minimum_traffic_per_window=100,
        config_version="1.0",
        config_fingerprint="f" * 64,
        last_guard_status="HEALTHY",
        last_guard_recommendation="PROCEED",
        last_guard_assessment={
            "overall_status": "HEALTHY",
            "recommendation": "PROCEED",
            "evidence_quality": "HIGH",
            "window_end": now.isoformat(),
            "rule_results": [],
        },
        created_at=now - timedelta(hours=5),
        updated_at=now,
    )
    db.add(r2)

    # 5. Rollout 3: Completed
    r3 = RolloutRecord(
        rollout_id="rollout-cc-3",
        feature_name="search_v2",
        environment="production",
        experiment_id="exp-3",
        snapshot_id=snap_id,
        status="SUCCESSFULLY_COMPLETED",
        is_experiment=True,
        rollout_type="MULTIVARIATE",
        control_variant="v1",
        treatment_variants=["v2"],
        variant_allocations=[{"variant": "v2", "percentage": 100.0}],
        required_metrics=["query_latency"],
        guard_policy={"rules": []},
        minimum_traffic_per_window=100,
        config_version="1.0",
        config_fingerprint="f" * 64,
        created_at=now - timedelta(days=2),
        updated_at=now - timedelta(hours=12),
    )
    db.add(r3)

    db.commit()

    # Chronicle events
    repo = ChronicleRepository(env.db_factory)
    repo.append_event(
        event_type=EventType.GATE_ASSESSMENT_READY,
        environment="production",
        feature_name="checkout_flow",
        source_component="gate",
        evidence_kind=EvidenceKind.PRODUCTION,
        payload={"overall_decision": "READY", "rules_checked": 6},
        rollout_id="rollout-cc-1",
        event_timestamp=now - timedelta(hours=1),
    )
    repo.append_event(
        event_type=EventType.INVESTIGATION_CREATED,
        environment="production",
        feature_name="checkout_flow",
        source_component="guard",
        evidence_kind=EvidenceKind.PRODUCTION,
        payload={"title": "High Error Rate in Checkout", "severity": "CRITICAL"},
        rollout_id="rollout-cc-1",
        event_timestamp=now - timedelta(minutes=30),
    )
    db.close()


class TestCommandCenterAPI:
    def test_unauthenticated_requests_return_401(self, cc_env) -> None:
        cc_env.set_user("ANONYMOUS")
        assert cc_env.client.get("/api/v1/command-center/summary").status_code == 401
        assert cc_env.client.get("/api/v1/command-center/attention-queue").status_code == 401
        assert cc_env.client.get("/api/v1/command-center/activity").status_code == 401
        assert cc_env.client.get("/api/v1/command-center/recommendations").status_code == 401

    def test_summary_metrics_accuracy(self, cc_env) -> None:
        seed_test_data(cc_env)
        cc_env.set_user("DEVELOPER")

        resp = cc_env.client.get("/api/v1/command-center/summary")
        assert resp.status_code == 200
        data = resp.json()

        # 2 active rollouts (r1 and r2; r3 is SUCCESSFULLY_COMPLETED)
        assert data["active_rollouts_count"] == 2

        # 1 active investigation (inv1 with severity CRITICAL)
        assert data["needs_attention_count"] == 1
        assert data["needs_attention_breakdown"]["CRITICAL"] == 1
        assert data["needs_attention_breakdown"]["WARNING"] == 0

        # Gate assessments in last 24h
        assert data["gate_assessments_24h_count"] >= 1
        assert data["gate_assessments_breakdown"]["READY"] >= 1

        # Monitoring status
        assert data["monitoring_status"] == "BOTH_CONNECTED_HEALTHY"
        assert data["flagsmith_health"]["is_connected"] is True
        assert data["prometheus_health"]["is_connected"] is True

    def test_attention_queue_grouping_and_details(self, cc_env) -> None:
        seed_test_data(cc_env)
        cc_env.set_user("OPERATOR")

        resp = cc_env.client.get("/api/v1/command-center/attention-queue")
        assert resp.status_code == 200
        queue = resp.json()

        # Only rollout 1 needs attention (rollout 2 is healthy, rollout 3 completed)
        assert len(queue) == 1
        item = queue[0]
        assert item["rollout_id"] == "rollout-cc-1"
        assert item["feature_name"] == "checkout_flow"
        assert item["project_name"] == "E-Commerce"
        assert item["highest_severity"] == "CRITICAL"
        assert item["guard_status"] == "CRITICAL"
        assert item["main_metric"] == "http_error_rate"
        assert item["observed_value"] == 0.09
        assert len(item["investigations"]) == 1
        assert item["investigations"][0]["investigation_id"] == "inv-cc-1"

        # Metric comparison details
        details = item["metric_details"]
        assert details is not None
        assert details["has_valid_comparison"] is True
        assert details["control_value"] == 0.01
        assert details["treatment_value"] == 0.09
        assert details["relative_difference"] == 8.0
        assert details["guard_recommendation"] == "ROLLBACK"

    def _add_breaching_rollout(self, cc_env, rollout_id: str, assessment: dict) -> None:
        """Persist an ACTIVE rollout whose Guard status is CRITICAL."""
        db = cc_env.db_factory()
        now = datetime.now(timezone.utc)
        db.add(
            RolloutRecord(
                rollout_id=rollout_id,
                feature_name=f"feature_{rollout_id}",
                environment="production",
                experiment_id=f"exp-{rollout_id}",
                snapshot_id=None,
                status="ACTIVE",
                is_experiment=True,
                rollout_type="CANARY",
                control_variant="control",
                treatment_variants=["treatment"],
                variant_allocations=[
                    {"variant": "control", "percentage": 90.0},
                    {"variant": "treatment", "percentage": 10.0},
                ],
                required_metrics=["http_error_rate"],
                guard_policy={"rules": []},
                minimum_traffic_per_window=100,
                config_version="1.0",
                config_fingerprint="f" * 64,
                last_guard_status="CRITICAL",
                last_guard_recommendation=assessment.get("recommendation"),
                last_guard_assessment=assessment,
                created_at=now - timedelta(hours=2),
                updated_at=now,
            )
        )
        db.commit()
        db.close()

    def test_attention_queue_reads_canonical_guard_assessment(self, cc_env) -> None:
        """Canonical GuardAssessment metric_evaluations must populate the details panel."""
        now = datetime.now(timezone.utc)
        self._add_breaching_rollout(
            cc_env,
            "rollout-canonical",
            {
                "overall_status": "CRITICAL",
                "recommendation": "ROLLBACK_RECOMMENDED",
                "evidence_quality": "SUFFICIENT",
                "window_start": (now - timedelta(minutes=5)).isoformat(),
                "window_end": now.isoformat(),
                "metric_evaluations": [
                    {
                        "metric_name": "http_error_rate",
                        "severity": "CRITICAL",
                        "control_value": 0.01,
                        "treatment_value": 0.09,
                        "absolute_difference": 0.08,
                        "relative_difference": 800.0,
                        "triggered_rules": [
                            {
                                "threshold": 0.05,
                                "message": "HTTP error rate exceeded 5% critical threshold",
                            }
                        ],
                    }
                ],
                "sample_counts": {"control": 2000, "treatment": 1950},
            },
        )
        cc_env.set_user("OPERATOR")
        queue = cc_env.client.get("/api/v1/command-center/attention-queue").json()
        item = next(i for i in queue if i["rollout_id"] == "rollout-canonical")

        assert item["main_metric"] == "http_error_rate"
        assert item["observed_value"] == 0.09
        assert item["observed_value_formatted"] == "9.00%"

        details = item["metric_details"]
        assert details is not None
        assert details["configured_threshold"] == 0.05
        assert details["control_value"] == 0.01
        assert details["treatment_value"] == 0.09
        assert details["has_valid_comparison"] is True
        assert details["sample_count_control"] == 2000
        assert details["sample_count_treatment"] == 1950
        assert details["evidence_quality"] == "SUFFICIENT"
        assert details["guard_recommendation"] == "ROLLBACK_RECOMMENDED"

    def test_attention_queue_never_claims_evidence_without_observation(self, cc_env) -> None:
        """A stored HIGH/ROLLBACK label must not survive when no metric was observed."""
        self._add_breaching_rollout(
            cc_env,
            "rollout-no-observation",
            {
                "overall_status": "CRITICAL",
                "recommendation": "ROLLBACK",
                "evidence_quality": "HIGH",
                "metric_evaluations": [
                    {
                        "metric_name": "http_error_rate",
                        "severity": "CRITICAL",
                        "control_value": 0.01,
                        "treatment_value": None,
                        "triggered_rules": [{"threshold": 0.05, "message": "breach"}],
                    }
                ],
            },
        )
        self._add_breaching_rollout(
            cc_env,
            "rollout-no-evaluations",
            {
                "overall_status": "CRITICAL",
                "recommendation": "ROLLBACK",
                "evidence_quality": "HIGH",
            },
        )
        cc_env.set_user("OPERATOR")
        queue = cc_env.client.get("/api/v1/command-center/attention-queue").json()

        unobserved = next(i for i in queue if i["rollout_id"] == "rollout-no-observation")
        assert unobserved["observed_value"] is None
        assert unobserved["observed_value_formatted"] == "Unavailable"
        assert unobserved["evidence_quality"] == "INSUFFICIENT"
        assert unobserved["metric_details"]["guard_recommendation"] == "INVESTIGATE"
        assert unobserved["metric_details"]["evidence_quality"] == "INSUFFICIENT"

        empty = next(i for i in queue if i["rollout_id"] == "rollout-no-evaluations")
        assert empty["main_metric"] == ""
        assert empty["evidence_quality"] == "INSUFFICIENT"
        assert empty["metric_details"] is None

    def test_activity_feed_chronicle_events(self, cc_env) -> None:
        seed_test_data(cc_env)
        cc_env.set_user("DEVELOPER")

        resp = cc_env.client.get("/api/v1/command-center/activity")
        assert resp.status_code == 200
        activity = resp.json()

        assert len(activity) >= 2
        descriptions = [a["description"] for a in activity]
        assert any("Gate pre-rollout validation" in d for d in descriptions)
        assert any("Investigation opened" in d for d in descriptions)

    def test_recommended_actions_role_tailoring(self, cc_env) -> None:
        seed_test_data(cc_env)

        # Developer sees investigation review
        cc_env.set_user("DEVELOPER")
        resp_dev = cc_env.client.get("/api/v1/command-center/recommendations")
        assert resp_dev.status_code == 200
        recs_dev = resp_dev.json()
        assert any(r["severity"] == "CRITICAL" for r in recs_dev)
        # Developer does not see operator actions like assign
        assert not any(r["required_role"] in ("ADMIN", "OPERATOR") for r in recs_dev)

        # Operator sees assignment and gate actions
        cc_env.set_user("OPERATOR")
        resp_op = cc_env.client.get("/api/v1/command-center/recommendations")
        assert resp_op.status_code == 200
        recs_op = resp_op.json()
        assert any("Assign Owner" in r["title"] for r in recs_op)
