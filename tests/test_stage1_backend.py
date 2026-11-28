"""Stage 1 backend correctness regression tests.

Covers:
- Chronicle read/verify API (events, streams, summary, per-stream/all integrity).
- Chronicle integrity detects tampering and reports skipped streams explicitly.
- Gate readiness semantics for empty metrics and unverified attribution.
- Command Center Gate deduplication/classification.
- Monitoring worker lifecycle/status and health endpoint states.
- Guard API mapping for missing Prometheus (424) and Chronicle failure (503).
- Prometheus API error sanitization helpers.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth.models import AdminUser, UserRole
from app.auth.security import create_session, hash_password
from app.command_center.service import CommandCenterService
from app.config import Settings, get_settings
from app.database import Base, get_db
from app.integrations.prometheus.exceptions import (
    PrometheusAuthenticationError,
    PrometheusConnectionError,
    PrometheusSSRFError,
)
from app.main import create_app
from app.rollouts.db_models import RolloutRecord
from app.services.errors import ChronicleWriteError, PrometheusNotConfiguredError
from app.services.guard_orchestrator import GuardOrchestrator
from app.services.monitoring_worker import MonitoringWorker
from rampart.chronicle.models import EventType, EvidenceKind
from rampart.chronicle.repository import ChronicleRepository
from rampart.chronicle.schema import ChronicleEventRecord
from rampart.gate.engine import GateEngine
from rampart.gate.models import (
    MetricReadiness,
    ReadinessStatus,
)
from rampart.gate.readiness import validate_monitoring_readiness
from tests.test_gate import make_valid_rollout_config


def _make_engine():
    return create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )


@pytest.fixture
def chronicle_api_env():
    """Isolated app/database with a developer session and Chronicle events."""
    engine = _make_engine()
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    app = create_app()

    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)

    db = session_factory()
    developer = AdminUser(
        username="stage1_developer",
        password_hash=hash_password("DeveloperPass123!"),
        role=UserRole.DEVELOPER,
        is_active=True,
    )
    db.add(developer)
    db.commit()
    db.refresh(developer)
    dev_session, dev_token = create_session(db, developer)
    csrf = dev_session.csrf_token
    db.commit()
    db.close()

    settings = get_settings()
    client.cookies.set(settings.SESSION_COOKIE_NAME, dev_token)
    client.headers["X-CSRF-Token"] = csrf

    repo = ChronicleRepository(session_factory=session_factory)
    now = datetime.now(timezone.utc)
    for stream_key, feature, events in (
        ("production:checkout_v2", "checkout_v2", [EventType.ROLLOUT_CREATED, EventType.GATE_ASSESSMENT_CREATED]),
        ("production:search_v3", "search_v3", [EventType.ROLLOUT_CREATED]),
    ):
        for event_type in events:
            repo.append_event(
                event_type=event_type,
                environment="production",
                feature_name=feature,
                source_component="test",
                evidence_kind=EvidenceKind.PRODUCTION,
                payload={"assessment_id": f"a-{feature}", "note": "stage1"},
                rollout_id=f"rollout-{feature}",
                event_timestamp=now,
            )

    class Env:
        def __init__(self):
            self.client = client
            self.engine = engine
            self.session_factory = session_factory
            self.repo = repo
            self.app = app

    return Env()


# ── Chronicle API ────────────────────────────────────────────────────────────


class TestChronicleApi:
    def test_lists_events_streams_and_summary(self, chronicle_api_env) -> None:
        client = chronicle_api_env.client

        events = client.get("/api/v1/chronicle/events")
        assert events.status_code == 200
        assert len(events.json()) == 3

        streams = client.get("/api/v1/chronicle/streams")
        assert streams.status_code == 200
        stream_data = streams.json()
        assert {s["stream_key"] for s in stream_data} == {
            "production:checkout_v2",
            "production:search_v3",
        }
        assert sum(s["event_count"] for s in stream_data) == 3

        summary = client.get("/api/v1/chronicle/summary")
        assert summary.status_code == 200
        body = summary.json()
        assert body["total_events"] == 3
        assert body["stream_count"] == 2
        assert body["evidence_kind_counts"]["PRODUCTION"] == 3

    def test_event_detail_and_not_found(self, chronicle_api_env) -> None:
        client = chronicle_api_env.client
        events = client.get("/api/v1/chronicle/events").json()
        event_id = events[0]["event_id"]

        detail = client.get(f"/api/v1/chronicle/events/{event_id}")
        assert detail.status_code == 200
        assert detail.json()["event_id"] == event_id

        missing = client.get("/api/v1/chronicle/events/does-not-exist")
        assert missing.status_code == 404

    def test_per_stream_integrity_valid(self, chronicle_api_env) -> None:
        client = chronicle_api_env.client
        response = client.get(
            "/api/v1/chronicle/integrity",
            params={"stream_key": "production:checkout_v2"},
        )
        assert response.status_code == 200
        body = response.json()
        assert body["is_valid"] is True
        assert body["event_count"] == 2
        assert [s["stream_key"] for s in body["streams_checked"]] == [
            "production:checkout_v2"
        ]
        assert body["streams_skipped"] == []

    def test_unknown_stream_integrity_returns_404(self, chronicle_api_env) -> None:
        response = chronicle_api_env.client.get(
            "/api/v1/chronicle/integrity",
            params={"stream_key": "missing:stream"},
        )
        assert response.status_code == 404

    def test_verify_all_reports_skipped_streams(self, chronicle_api_env) -> None:
        response = chronicle_api_env.client.get(
            "/api/v1/chronicle/integrity",
            params={"max_streams": 1},
        )
        assert response.status_code == 200
        body = response.json()
        assert body["is_valid"] is True
        assert len(body["streams_checked"]) == 1
        assert len(body["streams_skipped"]) == 1
        assert body["event_count"] == 2

    def test_integrity_detects_payload_tampering(self, chronicle_api_env) -> None:
        db = chronicle_api_env.session_factory()
        try:
            record = db.execute(
                select(ChronicleEventRecord).where(
                    ChronicleEventRecord.stream_key == "production:search_v3"
                )
            ).scalar_one()
            record.payload = {"tampered": True}
            db.commit()
        finally:
            db.close()

        response = chronicle_api_env.client.get(
            "/api/v1/chronicle/integrity",
            params={"stream_key": "production:search_v3"},
        )
        assert response.status_code == 200
        body = response.json()
        assert body["is_valid"] is False
        assert body["errors"]
        assert any("payload" in error.lower() for error in body["errors"])

    def test_chronicle_requires_authentication(self, chronicle_api_env) -> None:
        chronicle_api_env.client.cookies.clear()
        response = chronicle_api_env.client.get("/api/v1/chronicle/events")
        assert response.status_code == 401


# ── Gate readiness semantics ─────────────────────────────────────────────────


class TestGateReadinessSemantics:
    def test_empty_required_metrics_is_missing(self) -> None:
        config = make_valid_rollout_config(required_metrics=[])
        result = validate_monitoring_readiness(config)
        assert result.overall_status == ReadinessStatus.MISSING
        assert result.metrics == []
        assert result.warnings

    def test_unverified_metric_does_not_claim_attribution_failure(self) -> None:
        config = make_valid_rollout_config()
        verified = {
            metric: MetricReadiness(
                metric_name=metric,
                status=ReadinessStatus.UNVERIFIED,
                distinguishes_variants=False,
                details="Prometheus not connected.",
            )
            for metric in config.required_metrics
        }
        result = validate_monitoring_readiness(config, verified_metrics=verified)
        assert result.overall_status == ReadinessStatus.UNVERIFIED
        assert not any("does not distinguish" in warning for warning in result.warnings)
        assert any("unverified" in warning.lower() for warning in result.warnings)

    def test_available_metric_without_attribution_is_missing(self) -> None:
        config = make_valid_rollout_config()
        verified = {
            metric: MetricReadiness(
                metric_name=metric,
                status=ReadinessStatus.AVAILABLE,
                distinguishes_variants=False,
                details="Series found but no variant split.",
            )
            for metric in config.required_metrics
        }
        result = validate_monitoring_readiness(config, verified_metrics=verified)
        assert result.overall_status == ReadinessStatus.MISSING
        assert any("does not distinguish" in warning for warning in result.warnings)

    def test_engine_does_not_block_unverified_attribution(self) -> None:
        config = make_valid_rollout_config()
        verified = {
            metric: MetricReadiness(
                metric_name=metric,
                status=ReadinessStatus.UNVERIFIED,
                distinguishes_variants=False,
                details="Not checked.",
            )
            for metric in config.required_metrics
        }
        assessment = GateEngine().evaluate(config=config, verified_metrics=verified)
        assert not any(
            "[MONITORING_ATTRIBUTION]" in reason
            for reason in assessment.blocking_reasons
        )
        assert any("[MONITORING_UNVERIFIED]" in warning for warning in assessment.warnings)

    def test_engine_blocks_available_metric_without_attribution(self) -> None:
        config = make_valid_rollout_config()
        verified = {
            metric: MetricReadiness(
                metric_name=metric,
                status=ReadinessStatus.AVAILABLE,
                distinguishes_variants=False,
                details="No variant split.",
            )
            for metric in config.required_metrics
        }
        assessment = GateEngine().evaluate(config=config, verified_metrics=verified)
        assert any(
            "[MONITORING_ATTRIBUTION]" in reason
            for reason in assessment.blocking_reasons
        )


# ── Command Center Gate dedup ───────────────────────────────────────────────


class TestCommandCenterGateDedup:
    def test_created_and_outcome_events_count_once(self) -> None:
        engine = _make_engine()
        Base.metadata.create_all(bind=engine)
        session_factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        repo = ChronicleRepository(session_factory=session_factory)
        now = datetime.now(timezone.utc)

        # Assessment 1: CREATED + READY (must count once as READY).
        for event_type in (
            EventType.GATE_ASSESSMENT_CREATED,
            EventType.GATE_ASSESSMENT_READY,
        ):
            repo.append_event(
                event_type=event_type,
                environment="production",
                feature_name="checkout_v2",
                source_component="gate",
                evidence_kind=EvidenceKind.PRODUCTION,
                payload={"assessment_id": "assessment-ready"},
                event_timestamp=now,
            )

        # Assessment 2: CREATED only, payload says BLOCKED (must count once).
        repo.append_event(
            event_type=EventType.GATE_ASSESSMENT_CREATED,
            environment="production",
            feature_name="search_v3",
            source_component="gate",
            evidence_kind=EvidenceKind.PRODUCTION,
            payload={"assessment_id": "assessment-blocked", "overall_status": "BLOCKED"},
            event_timestamp=now,
        )

        db = session_factory()
        try:
            summary = CommandCenterService.get_summary(db=db, chronicle_repo=repo)
        finally:
            db.close()

        assert summary.gate_assessments_24h_count == 2
        assert summary.gate_assessments_breakdown["READY"] == 1
        assert summary.gate_assessments_breakdown["BLOCKED"] == 1
        assert summary.gate_assessments_breakdown["WARNING"] == 0


# ── Monitoring worker lifecycle ─────────────────────────────────────────────


class TestMonitoringWorkerStatus:
    def test_disabled_worker_reports_disabled(self) -> None:
        settings = get_settings().model_copy(update={"MONITORING_WORKER_ENABLED": False})
        worker = MonitoringWorker(settings=settings)
        assert worker.status()["state"] == "DISABLED"
        assert worker.status()["enabled"] is False

    def test_enabled_but_not_started_reports_stopped(self) -> None:
        settings = get_settings().model_copy(update={"MONITORING_WORKER_ENABLED": True})
        worker = MonitoringWorker(settings=settings)
        assert worker.status()["state"] == "STOPPED"

    def test_started_worker_reports_running_then_stopped(self) -> None:
        settings = get_settings().model_copy(update={"MONITORING_WORKER_ENABLED": True})
        worker = MonitoringWorker(settings=settings, poll_interval_seconds=5.0)
        # Avoid touching a database during this lifecycle test.
        worker.run_once = lambda: 0  # type: ignore[method-assign]
        worker.start()
        try:
            assert worker.status()["state"] == "RUNNING"
            assert worker.status()["is_running"] is True
        finally:
            worker.stop()
        assert worker.status()["state"] == "STOPPED"

    def test_health_endpoint_distinguishes_disabled_and_unavailable(self) -> None:
        app = create_app()
        app.state.monitoring_worker = None

        disabled_settings = get_settings().model_copy(
            update={"MONITORING_WORKER_ENABLED": False}
        )
        app.dependency_overrides[get_settings] = lambda: disabled_settings
        client = TestClient(app)
        response = client.get("/api/v1/health/monitoring-worker")
        assert response.status_code == 200
        assert response.json()["state"] == "DISABLED"

        enabled_settings = get_settings().model_copy(
            update={"MONITORING_WORKER_ENABLED": True}
        )
        app.dependency_overrides[get_settings] = lambda: enabled_settings
        response = client.get("/api/v1/health/monitoring-worker")
        assert response.status_code == 200
        body = response.json()
        assert body["state"] == "UNAVAILABLE"
        assert body["enabled"] is True
        assert body["is_running"] is False


# ── Guard API error mapping ─────────────────────────────────────────────────


@pytest.fixture
def guard_api_env():
    engine = _make_engine()
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    app = create_app()

    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    settings = get_settings()

    db = session_factory()
    operator = AdminUser(
        username="stage1_operator",
        password_hash=hash_password("OperatorPass123!"),
        role=UserRole.OPERATOR,
        is_active=True,
    )
    db.add(operator)
    db.commit()
    db.refresh(operator)
    session, token = create_session(db, operator)
    csrf = session.csrf_token
    db.commit()

    rollout = RolloutRecord(
        rollout_id="rollout-stage1-guard",
        feature_name="checkout_v2",
        environment="production",
        experiment_id="exp-stage1",
        status="ACTIVE",
        is_experiment=True,
        rollout_type="CANARY",
        control_variant="control",
        treatment_variants=["treatment"],
        variant_allocations=[
            {"variant": "control", "percentage": 50.0},
            {"variant": "treatment", "percentage": 50.0},
        ],
        required_metrics=["error_rate"],
        guard_policy={"rules": []},
        minimum_traffic_per_window=100,
        config_version="1.0",
        config_fingerprint="f" * 64,
    )
    db.add(rollout)
    db.commit()
    db.close()

    client.cookies.set(settings.SESSION_COOKIE_NAME, token)
    client.headers["X-CSRF-Token"] = csrf

    class Env:
        def __init__(self):
            self.client = client
            self.app = app
            self.session_factory = session_factory

    return Env()


class TestGuardApiErrorMapping:
    def test_missing_prometheus_maps_to_424(self, guard_api_env, monkeypatch) -> None:
        def raise_missing(*args: Any, **kwargs: Any):
            raise PrometheusNotConfiguredError(
                "Prometheus integration is not configured or not connected."
            )

        monkeypatch.setattr(GuardOrchestrator, "evaluate_rollout", raise_missing)
        response = guard_api_env.client.post(
            "/api/v1/rollouts/rollout-stage1-guard/guard/evaluate"
        )
        assert response.status_code == 424
        detail = response.json()["detail"]
        assert "Prometheus" in detail
        assert "not configured" in detail.lower()

    def test_chronicle_failure_maps_to_503(self, guard_api_env, monkeypatch) -> None:
        def raise_chronicle(*args: Any, **kwargs: Any):
            raise ChronicleWriteError("Guard evidence could not be written.")

        monkeypatch.setattr(GuardOrchestrator, "evaluate_rollout", raise_chronicle)
        response = guard_api_env.client.post(
            "/api/v1/rollouts/rollout-stage1-guard/guard/evaluate"
        )
        assert response.status_code == 503
        detail = response.json()["detail"]
        assert "Chronicle" in detail
        assert "not committed" in detail

    def test_unexpected_error_does_not_leak_exception_text(
        self, guard_api_env, monkeypatch
    ) -> None:
        def raise_secret(*args: Any, **kwargs: Any):
            raise RuntimeError("postgresql://user:password@internal-host/db failed")

        monkeypatch.setattr(GuardOrchestrator, "evaluate_rollout", raise_secret)
        response = guard_api_env.client.post(
            "/api/v1/rollouts/rollout-stage1-guard/guard/evaluate"
        )
        assert response.status_code == 500
        detail = response.json()["detail"]
        assert "password" not in detail
        assert "internal-host" not in detail
        assert "suppressed" in detail.lower()


# ── Prometheus sanitization ─────────────────────────────────────────────────


class TestPrometheusSanitization:
    def test_production_defaults_deny_private_and_insecure_targets(self) -> None:
        fields = Settings.model_fields
        assert fields["PROMETHEUS_ALLOW_INSECURE_HTTP"].default is False
        assert fields["PROMETHEUS_ALLOW_PRIVATE_IPS"].default is False
        assert fields["MONITORING_WORKER_ENABLED"].default is False

    def test_safe_messages_hide_internal_details(self) -> None:
        from app.api.v1.integrations_prometheus import _safe_prometheus_message

        cases = [
            (PrometheusSSRFError("blocked 10.0.0.5"), "security policy"),
            (PrometheusAuthenticationError("401 for user admin"), "authentication failed"),
            (PrometheusConnectionError("dial tcp 10.0.0.5:9090 refused"), "could not reach"),
        ]
        for exc, expected in cases:
            message = _safe_prometheus_message(exc)
            assert expected in message.lower()
            assert "10.0.0.5" not in message
            assert "admin" not in message

    def test_stored_legacy_error_is_redacted(self) -> None:
        from app.api.v1.integrations_prometheus import _safe_stored_error

        assert _safe_stored_error(None) is None
        assert _safe_stored_error("Prometheus authentication failed.") == (
            "Prometheus authentication failed."
        )
        assert _safe_stored_error("dial tcp 10.0.0.5:9090 refused") == (
            "Prometheus connection test failed. See server logs."
        )

    def test_test_details_are_allowlisted(self) -> None:
        from app.api.v1.integrations_prometheus import _safe_test_details
        from app.integrations.prometheus.models import PrometheusConnectionTestResult

        result = PrometheusConnectionTestResult(
            success=False,
            stage="CONNECTIVITY",
            error_type="ConnectionError",
            message="dial tcp 10.0.0.5:9090 refused",
            details={
                "available_metrics_count": 2,
                "series_count": 0,
                "status_code": 502,
                "endpoint": "http://10.0.0.5:9090",
                "raw_error": "dial tcp 10.0.0.5:9090 refused",
            },
        )
        details = _safe_test_details(result)
        assert details == {
            "available_metrics_count": 2,
            "series_count": 0,
            "status_code": 502,
        }
