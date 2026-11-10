"""Tests for RAMPART Component 5 — Chronicle: Evidence Store and Incident Timeline."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from rampart.chronicle import (
    ChronicleConflictError,
    ChronicleRepository,
    ChronicleSecurityError,
    ChronicleService,
    ChronicleValidationError,
    EventType,
    EvidenceKind,
    IntegrityVerifier,
    init_db,
)
from rampart.chronicle.hashing import (
    calculate_payload_hash,
    to_canonical_json_bytes,
)
from rampart.gate.engine import GateEngine
from rampart.gate.models import ReadinessStatus, RolloutConfig, VariantAllocation
from rampart.guard.engine import GuardEngine
from rampart.guard.models import NormalizedObservation
from rampart.guard.policy import GuardPolicy


# ── Test Fixtures ─────────────────────────────────────────────────────────────

@pytest.fixture
def in_memory_repo() -> ChronicleRepository:
    """Provide a clean in-memory SQLite repository for tests."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    init_db(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    return ChronicleRepository(session_factory=session_factory)


@pytest.fixture
def chronicle_service(in_memory_repo: ChronicleRepository) -> ChronicleService:
    """Provide a ChronicleService backed by the in-memory SQLite repository."""
    return ChronicleService(repository=in_memory_repo)


def make_valid_observation(
    feature_name: str = "search_ranking",
    experiment_id: str = "exp_search_01",
    control_samples: int = 500,
    treatment_samples: int = 500,
    control_errors: int = 5,
    treatment_errors: int = 5,
    now: datetime | None = None,
) -> NormalizedObservation:
    eval_time = now or datetime.now(timezone.utc)
    w_end = eval_time - timedelta(seconds=10)
    w_start = w_end - timedelta(seconds=300)
    return NormalizedObservation(
        feature_name=feature_name,
        experiment_id=experiment_id,
        control_variant="control",
        treatment_variant="treatment",
        window_start=w_start,
        window_end=w_end,
        evaluated_at=eval_time,
        control_sample_count=control_samples,
        treatment_sample_count=treatment_samples,
        control_error_count=control_errors,
        treatment_error_count=treatment_errors,
        control_p95_latency_ms=120.0,
        treatment_p95_latency_ms=125.0,
        data_freshness_seconds=10.0,
    )


# ── 1. Event Creation & Provenance Tests ──────────────────────────────────────

class TestEventCreationAndProvenance:
    def test_append_event_creates_immutable_envelope(
        self, in_memory_repo: ChronicleRepository
    ) -> None:
        event = in_memory_repo.append_event(
            event_type=EventType.ROLLOUT_CREATED,
            environment="production",
            feature_name="checkout_flow",
            source_component="rollout",
            evidence_kind=EvidenceKind.SYSTEM_GENERATED,
            payload={"version": "1.0.0", "description": "Initial rollout creation"},
        )

        assert event.event_id is not None
        assert event.stream_key == "production:checkout_flow"
        assert event.stream_sequence == 1
        assert event.event_type == EventType.ROLLOUT_CREATED
        assert event.evidence_kind == EvidenceKind.SYSTEM_GENERATED
        assert event.previous_event_hash is None
        assert len(event.payload_hash) == 64
        assert len(event.event_hash) == 64
        assert event.event_timestamp.tzinfo is not None
        assert event.recorded_timestamp.tzinfo is not None

    def test_gate_simulation_vs_production_provenance_distinction(
        self, chronicle_service: ChronicleService
    ) -> None:
        # Gate assessment recording MUST be classified as SIMULATED evidence
        gate_engine = GateEngine()
        cfg = RolloutConfig(
            feature_name="checkout_flow",
            environment="production",
            experiment_id="exp_01",
            control_variant="control",
            treatment_variants=["treatment"],
            variant_allocations=[
                VariantAllocation(variant="control", percentage=50.0),
                VariantAllocation(variant="treatment", percentage=50.0),
            ],
            minimum_traffic_per_window=500,
        )
        gate_assessment = gate_engine.evaluate(
            cfg,
            verified_metrics={
                "error_rate": ReadinessStatus.AVAILABLE,
                "latency_p95": ReadinessStatus.AVAILABLE,
            },
        )
        gate_event = chronicle_service.record_gate_assessment(gate_assessment)
        assert gate_event.evidence_kind == EvidenceKind.SIMULATED
        assert gate_event.source_component == "gate"
        assert gate_event.payload["is_simulated_evidence"] is True

        # Guard assessment recording MUST be classified as PRODUCTION evidence
        obs = make_valid_observation(feature_name="checkout_flow")
        guard_policy = GuardPolicy()
        guard_engine = GuardEngine(policy=guard_policy)
        guard_assessment, _ = guard_engine.evaluate(obs)

        guard_event = chronicle_service.record_guard_assessment(
            assessment=guard_assessment,
            observation=obs,
            guard_policy=guard_policy,
        )
        assert guard_event.evidence_kind == EvidenceKind.PRODUCTION
        assert guard_event.source_component == "guard"

    def test_operator_action_provenance(
        self, chronicle_service: ChronicleService
    ) -> None:
        event = chronicle_service.record_operator_action(
            action_type=EventType.OPERATOR_APPROVED_ACTION,
            environment="production",
            feature_name="checkout_flow",
            operator_role="site-reliability-engineer",
            reason="Canary verification completed without regression.",
        )
        assert event.evidence_kind == EvidenceKind.OPERATOR_RECORDED
        assert event.source_component == "operator"
        assert event.payload["operator_role"] == "site-reliability-engineer"


# ── 2. Evidence Snapshots & Preservation Tests ───────────────────────────────

class TestEvidenceSnapshots:
    def test_guard_assessment_preserves_exact_evaluation_evidence(
        self, chronicle_service: ChronicleService
    ) -> None:
        policy = GuardPolicy(policy_id="strict_checkout_v1", policy_version="2.1.0")
        obs = make_valid_observation(
            feature_name="checkout_flow",
            experiment_id="exp_checkout_01",
            control_samples=1000,
            treatment_samples=1000,
            control_errors=10,
            treatment_errors=150,  # Severe degradation
        )
        guard_engine = GuardEngine(policy=policy)
        assessment, _ = guard_engine.evaluate(obs)

        event = chronicle_service.record_guard_assessment(
            assessment=assessment,
            observation=obs,
            guard_policy=policy,
            environment="production",
        )

        assert event.event_type in (
            EventType.GUARD_ASSESSMENT_CREATED,
            EventType.GUARD_RISK_STATUS_CHANGED,
        )
        payload = event.payload
        assert payload["policy_version"] == "2.1.0"
        assert payload["recommendation"] == assessment.recommendation.value
        assert payload["observation"]["treatment_error_count"] == 150
        assert payload["observation"]["control_error_count"] == 10
        assert len(payload["triggered_rules"]) == len(assessment.triggered_rules)
        assert payload["observation_window_start"] is not None
        assert payload["observation_window_end"] is not None

    def test_gate_assessment_preserves_scenario_results(
        self, chronicle_service: ChronicleService
    ) -> None:
        gate_engine = GateEngine()
        cfg = RolloutConfig(
            feature_name="checkout_flow",
            environment="production",
            experiment_id="exp_01",
            control_variant="control",
            treatment_variants=["treatment"],
            variant_allocations=[
                VariantAllocation(variant="control", percentage=50.0),
                VariantAllocation(variant="treatment", percentage=50.0),
            ],
            minimum_traffic_per_window=500,
        )
        gate_assessment = gate_engine.evaluate(
            cfg,
            verified_metrics={
                "error_rate": ReadinessStatus.AVAILABLE,
                "latency_p95": ReadinessStatus.AVAILABLE,
            },
        )
        event = chronicle_service.record_gate_assessment(gate_assessment)

        payload = event.payload
        assert payload["config_fingerprint"] == cfg.config_fingerprint
        assert payload["config_validation"]["is_valid"] is True
        assert payload["monitoring_readiness"]["overall_status"] == "AVAILABLE"
        assert len(payload["scenario_results"]) == 6
        assert all(s["passed"] for s in payload["scenario_results"])

    def test_metric_observation_preservation(
        self, chronicle_service: ChronicleService
    ) -> None:
        obs = make_valid_observation(feature_name="pricing_service")
        event = chronicle_service.record_metric_observation(obs, environment="staging")

        assert event.event_type == EventType.METRIC_OBSERVATION_RECORDED
        assert event.evidence_kind == EvidenceKind.PRODUCTION
        payload = event.payload
        assert payload["feature_name"] == "pricing_service"
        assert payload["control_sample_count"] == 500
        assert payload["treatment_sample_count"] == 500
        assert payload["source"] == "normalized"


# ── 3. Cryptographic Hashing & Chain Integrity Tests ─────────────────────────

class TestIntegrityAndHashChaining:
    def test_canonical_json_bytes_is_deterministic(self) -> None:
        d1 = {"b": 2, "a": 1, "c": [3, 2, 1]}
        d2 = {"c": [3, 2, 1], "a": 1, "b": 2}
        assert to_canonical_json_bytes(d1) == to_canonical_json_bytes(d2)

    def test_payload_hash_changes_with_content(self) -> None:
        h1 = calculate_payload_hash({"count": 10})
        h2 = calculate_payload_hash({"count": 11})
        assert h1 != h2

    def test_event_stream_forms_cryptographic_hash_chain(
        self, in_memory_repo: ChronicleRepository
    ) -> None:
        stream = "production:search_ranking"
        e1 = in_memory_repo.append_event(
            event_type=EventType.ROLLOUT_CREATED,
            environment="production",
            feature_name="search_ranking",
            source_component="rollout",
            evidence_kind=EvidenceKind.SYSTEM_GENERATED,
            payload={"version": "1.0"},
            stream_key=stream,
        )
        assert e1.stream_sequence == 1
        assert e1.previous_event_hash is None

        e2 = in_memory_repo.append_event(
            event_type=EventType.ROLLOUT_STARTED,
            environment="production",
            feature_name="search_ranking",
            source_component="rollout",
            evidence_kind=EvidenceKind.SYSTEM_GENERATED,
            payload={"version": "1.0", "active": True},
            stream_key=stream,
        )
        assert e2.stream_sequence == 2
        assert e2.previous_event_hash == e1.event_hash

        e3 = in_memory_repo.append_event(
            event_type=EventType.ROLLOUT_COMPLETED,
            environment="production",
            feature_name="search_ranking",
            source_component="rollout",
            evidence_kind=EvidenceKind.SYSTEM_GENERATED,
            payload={"version": "1.0", "status": "completed"},
            stream_key=stream,
        )
        assert e3.stream_sequence == 3
        assert e3.previous_event_hash == e2.event_hash

        # Audit stream integrity
        verifier = IntegrityVerifier(repository=in_memory_repo)
        result = verifier.verify_stream(stream)
        assert result.is_valid is True
        assert result.event_count == 3
        assert len(result.errors) == 0

    def test_tamper_detection_on_modified_payload(
        self, in_memory_repo: ChronicleRepository
    ) -> None:
        stream = "production:auth_service"
        in_memory_repo.append_event(
            event_type=EventType.ROLLOUT_CREATED,
            environment="production",
            feature_name="auth_service",
            source_component="rollout",
            evidence_kind=EvidenceKind.SYSTEM_GENERATED,
            payload={"status": "original"},
            stream_key=stream,
        )
        events = in_memory_repo.get_stream_events(stream)
        assert len(events) == 1

        # Simulate tampering with the payload
        tampered_event = events[0].model_copy(
            update={"payload": {"status": "tampered_by_attacker"}}
        )
        audit = IntegrityVerifier.verify_events([tampered_event], stream_key=stream)
        assert audit.is_valid is False
        assert any("Corrupted payload" in err for err in audit.errors)

    def test_tamper_detection_on_broken_chain_link(
        self, in_memory_repo: ChronicleRepository
    ) -> None:
        stream = "production:feed_service"
        e1 = in_memory_repo.append_event(
            event_type=EventType.ROLLOUT_CREATED,
            environment="production",
            feature_name="feed_service",
            source_component="rollout",
            evidence_kind=EvidenceKind.SYSTEM_GENERATED,
            payload={"step": 1},
            stream_key=stream,
        )
        e2 = in_memory_repo.append_event(
            event_type=EventType.ROLLOUT_STARTED,
            environment="production",
            feature_name="feed_service",
            source_component="rollout",
            evidence_kind=EvidenceKind.SYSTEM_GENERATED,
            payload={"step": 2},
            stream_key=stream,
        )

        # Break the link in e2
        broken_e2 = e2.model_copy(update={"previous_event_hash": "0" * 64})
        audit = IntegrityVerifier.verify_events([e1, broken_e2], stream_key=stream)
        assert audit.is_valid is False
        assert any("Broken chain link" in err for err in audit.errors)

    def test_gap_detection_on_missing_intermediate_event(
        self, in_memory_repo: ChronicleRepository
    ) -> None:
        stream = "production:cart_service"
        e1 = in_memory_repo.append_event(
            event_type=EventType.ROLLOUT_CREATED,
            environment="production",
            feature_name="cart_service",
            source_component="rollout",
            evidence_kind=EvidenceKind.SYSTEM_GENERATED,
            payload={"seq": 1},
            stream_key=stream,
        )
        e2 = in_memory_repo.append_event(
            event_type=EventType.ROLLOUT_STARTED,
            environment="production",
            feature_name="cart_service",
            source_component="rollout",
            evidence_kind=EvidenceKind.SYSTEM_GENERATED,
            payload={"seq": 2},
            stream_key=stream,
        )
        assert e2.stream_sequence == 2
        e3 = in_memory_repo.append_event(
            event_type=EventType.ROLLOUT_COMPLETED,
            environment="production",
            feature_name="cart_service",
            source_component="rollout",
            evidence_kind=EvidenceKind.SYSTEM_GENERATED,
            payload={"seq": 3},
            stream_key=stream,
        )

        # Audit with missing intermediate event e2
        audit = IntegrityVerifier.verify_events([e1, e3], stream_key=stream)
        assert audit.is_valid is False
        assert any("Sequence gap detected" in err for err in audit.errors)


# ── 4. Persistence & Append-Only Concurrency Tests ───────────────────────────

class TestPersistenceAndConcurrency:
    def test_duplicate_event_id_raises_conflict_error(
        self, in_memory_repo: ChronicleRepository
    ) -> None:
        fixed_id = "test-event-id-12345"
        in_memory_repo.append_event(
            event_type=EventType.ROLLOUT_CREATED,
            environment="production",
            feature_name="checkout",
            source_component="rollout",
            evidence_kind=EvidenceKind.SYSTEM_GENERATED,
            payload={"version": "1.0"},
            event_id=fixed_id,
        )

        with pytest.raises(ChronicleConflictError, match="duplicate event_id"):
            in_memory_repo.append_event(
                event_type=EventType.ROLLOUT_STARTED,
                environment="production",
                feature_name="checkout",
                source_component="rollout",
                evidence_kind=EvidenceKind.SYSTEM_GENERATED,
                payload={"version": "1.0"},
                event_id=fixed_id,
            )

    def test_append_only_enforcement(self, in_memory_repo: ChronicleRepository) -> None:
        # Verify repository does not expose update or delete methods
        assert not hasattr(in_memory_repo, "update_event")
        assert not hasattr(in_memory_repo, "delete_event")
        assert not hasattr(in_memory_repo, "modify_event")

    def test_independent_streams_do_not_interfere(
        self, in_memory_repo: ChronicleRepository
    ) -> None:
        stream_a = "production:service_a"
        stream_b = "production:service_b"

        e_a1 = in_memory_repo.append_event(
            event_type=EventType.ROLLOUT_CREATED,
            environment="production",
            feature_name="service_a",
            source_component="rollout",
            evidence_kind=EvidenceKind.SYSTEM_GENERATED,
            payload={"name": "A"},
            stream_key=stream_a,
        )
        e_b1 = in_memory_repo.append_event(
            event_type=EventType.ROLLOUT_CREATED,
            environment="production",
            feature_name="service_b",
            source_component="rollout",
            evidence_kind=EvidenceKind.SYSTEM_GENERATED,
            payload={"name": "B"},
            stream_key=stream_b,
        )

        assert e_a1.stream_sequence == 1
        assert e_b1.stream_sequence == 1
        assert e_a1.previous_event_hash is None
        assert e_b1.previous_event_hash is None


# ── 5. Queries & Incident Timeline Tests ─────────────────────────────────────

class TestQueriesAndTimelines:
    def test_feature_timeline_pagination(
        self, chronicle_service: ChronicleService
    ) -> None:
        for i in range(15):
            chronicle_service.record_rollout_event(
                event_type=EventType.ROLLOUT_ALLOCATION_CHANGED,
                environment="production",
                feature_name="feed_algorithm",
                experiment_id="exp_feed_01",
                rollout_id="rollout_01",
                payload={"allocation_step": i},
            )

        # Page 1: 10 items
        page1 = chronicle_service.get_feature_timeline(
            environment="production",
            feature_name="feed_algorithm",
            limit=10,
            offset=0,
        )
        assert len(page1) == 10
        assert page1[0].payload["allocation_step"] == 0
        assert page1[9].payload["allocation_step"] == 9

        # Page 2: remaining 5 items
        page2 = chronicle_service.get_feature_timeline(
            environment="production",
            feature_name="feed_algorithm",
            limit=10,
            offset=10,
        )
        assert len(page2) == 5
        assert page2[0].payload["allocation_step"] == 10
        assert page2[4].payload["allocation_step"] == 14

    def test_incident_timeline_links_related_events(
        self, chronicle_service: ChronicleService
    ) -> None:
        inc_id = "inc-2026-11-001"
        feature = "billing_checkout"

        # 1. Incident opened
        e_open = chronicle_service.record_incident_event(
            incident_id=inc_id,
            event_type=EventType.INCIDENT_OPENED,
            environment="production",
            feature_name=feature,
            payload={"severity": "SEV1", "summary": "Elevated error rate post rollout"},
        )
        assert e_open.event_id is not None

        # 2. Operator requests rollback
        e_action = chronicle_service.record_operator_action(
            action_type=EventType.ROLLBACK_REQUESTED,
            environment="production",
            feature_name=feature,
            operator_role="incident-commander",
            reason="Automated rollback requested due to breach",
            incident_id=inc_id,
        )
        assert e_action.event_id is not None

        # 3. Incident resolved
        e_resolved = chronicle_service.record_incident_event(
            incident_id=inc_id,
            event_type=EventType.INCIDENT_RESOLVED,
            environment="production",
            feature_name=feature,
            payload={"resolution": "Traffic reverted to baseline"},
        )
        assert e_resolved.event_id is not None

        timeline = chronicle_service.get_incident_timeline(incident_id=inc_id)
        assert len(timeline) == 3
        assert timeline[0].event_type == EventType.INCIDENT_OPENED
        assert timeline[1].event_type == EventType.ROLLBACK_REQUESTED
        assert timeline[2].event_type == EventType.INCIDENT_RESOLVED
        assert all(ev.incident_id == inc_id for ev in timeline)

    def test_correlation_id_query(self, chronicle_service: ChronicleService) -> None:
        corr_id = "req-corr-9999"
        chronicle_service.record_rollout_event(
            event_type=EventType.ROLLOUT_STARTED,
            environment="production",
            feature_name="search",
            experiment_id="exp_01",
            rollout_id="r_01",
            payload={"step": 1},
            correlation_id=corr_id,
        )
        chronicle_service.record_rollout_event(
            event_type=EventType.ROLLOUT_PAUSED,
            environment="production",
            feature_name="search",
            experiment_id="exp_01",
            rollout_id="r_01",
            payload={"step": 2},
            correlation_id=corr_id,
        )

        events = chronicle_service.get_correlated_events(correlation_id=corr_id)
        assert len(events) == 2
        assert all(e.correlation_id == corr_id for e in events)

    def test_invalid_query_bounds_rejected(
        self, in_memory_repo: ChronicleRepository
    ) -> None:
        with pytest.raises(ChronicleValidationError, match="limit must be between 1 and 500"):
            in_memory_repo.list_events(limit=0)

        with pytest.raises(ChronicleValidationError, match="limit must be between 1 and 500"):
            in_memory_repo.list_events(limit=501)

        with pytest.raises(ChronicleValidationError, match="offset must be non-negative"):
            in_memory_repo.list_events(offset=-1)


# ── 6. Security & Data Minimization Tests ─────────────────────────────────────

class TestSecurityAndDataMinimization:
    def test_prohibited_key_identity_rejected(
        self, in_memory_repo: ChronicleRepository
    ) -> None:
        with pytest.raises(ChronicleSecurityError, match="prohibited key detected"):
            in_memory_repo.append_event(
                event_type=EventType.ROLLOUT_CREATED,
                environment="production",
                feature_name="auth",
                source_component="test",
                evidence_kind=EvidenceKind.PRODUCTION,
                payload={"identity": "user_12345"},
            )

    def test_prohibited_key_user_id_rejected(
        self, in_memory_repo: ChronicleRepository
    ) -> None:
        with pytest.raises(ChronicleSecurityError, match="prohibited key detected"):
            in_memory_repo.append_event(
                event_type=EventType.ROLLOUT_CREATED,
                environment="production",
                feature_name="auth",
                source_component="test",
                evidence_kind=EvidenceKind.PRODUCTION,
                payload={"user_id": "usr-987"},
            )

    def test_prohibited_key_token_or_secret_rejected(
        self, in_memory_repo: ChronicleRepository
    ) -> None:
        with pytest.raises(ChronicleSecurityError, match="prohibited key detected"):
            in_memory_repo.append_event(
                event_type=EventType.ROLLOUT_CREATED,
                environment="production",
                feature_name="auth",
                source_component="test",
                evidence_kind=EvidenceKind.PRODUCTION,
                payload={"api_key": "xyz123"},
            )

    def test_nested_email_address_in_value_rejected(
        self, in_memory_repo: ChronicleRepository
    ) -> None:
        with pytest.raises(ChronicleSecurityError, match="email address detected"):
            in_memory_repo.append_event(
                event_type=EventType.ROLLOUT_CREATED,
                environment="production",
                feature_name="auth",
                source_component="test",
                evidence_kind=EvidenceKind.PRODUCTION,
                payload={
                    "metadata": {
                        "contact": "alice.operator@internal-domain.com",
                    }
                },
            )

    def test_sensitive_url_in_value_rejected(
        self, in_memory_repo: ChronicleRepository
    ) -> None:
        with pytest.raises(ChronicleSecurityError, match="URL/endpoint detected"):
            in_memory_repo.append_event(
                event_type=EventType.ROLLOUT_CREATED,
                environment="production",
                feature_name="auth",
                source_component="test",
                evidence_kind=EvidenceKind.PRODUCTION,
                payload={
                    "webhook_target": "https://hooks.slack.com/services/T00/B00/X00",
                },
            )

    def test_bearer_token_in_value_rejected(
        self, in_memory_repo: ChronicleRepository
    ) -> None:
        with pytest.raises(ChronicleSecurityError, match="access token/credential detected"):
            in_memory_repo.append_event(
                event_type=EventType.ROLLOUT_CREATED,
                environment="production",
                feature_name="auth",
                source_component="test",
                evidence_kind=EvidenceKind.PRODUCTION,
                payload={"auth_header": "Bearer sk_live_999988887777"},
            )

    def test_security_error_message_does_not_leak_sensitive_content(
        self, in_memory_repo: ChronicleRepository
    ) -> None:
        secret_email = "victim.secret.user@corporation.com"
        try:
            in_memory_repo.append_event(
                event_type=EventType.ROLLOUT_CREATED,
                environment="production",
                feature_name="auth",
                source_component="test",
                evidence_kind=EvidenceKind.PRODUCTION,
                payload={"diagnostic_info": secret_email},
            )
            pytest.fail("Should have raised ChronicleSecurityError")
        except ChronicleSecurityError as exc:
            # The exception message must NOT contain the raw email!
            assert secret_email not in str(exc)
            assert "email address detected" in str(exc)

