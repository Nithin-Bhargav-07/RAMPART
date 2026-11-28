"""Deterministic seeder for the isolated RAMPART Demo Mode database.

Guarantees:
- Never touches operational `rampart.db` or operational user credentials.
- Wipes and re-seeds `rampart_demo.db` cleanly so repeated loads or resets never
  create duplicate records or stale cross-scenario state.
- Runs real `GateEngine`, `GuardEngine`, and `ChronicleService` over deterministic
  inputs and fixed UTC timestamps so every recording is 100% repeatable.
- Marks all snapshots as `SYNTHETIC_FIXTURE` and all Chronicle telemetry/Gate
  events as `SIMULATED` (or `OPERATOR_RECORDED`/`SYSTEM_GENERATED` with explicit
  demo attribution).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import delete
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.auth.models import AdminSession, AdminUser, UserRole
from app.database import Base
from app.integrations.flagsmith.db_models import FlagsmithIntegration, FlagsmithSnapshotRecord
from app.integrations.prometheus.db_models import PrometheusIntegration
from app.investigations.db_models import InvestigationNoteRecord, InvestigationRecord
from app.rollouts.db_models import (
    GuardStateRecord,
    RolloutLifecycleTransitionRecord,
    RolloutRecord,
)
from rampart.chronicle.models import EventType, EvidenceKind
from rampart.chronicle.repository import ChronicleRepository
from rampart.chronicle.schema import ChronicleEventRecord
from rampart.chronicle.service import ChronicleService
from rampart.gate.engine import GateEngine
from rampart.gate.models import ReadinessStatus, RolloutConfig, VariantAllocation
from rampart.guard.engine import GuardEngine
from rampart.guard.models import NormalizedObservation
from rampart.guard.policy import GuardPolicy
from rampart.guard.state import GuardState

# Fixed reference anchor so every scenario load/reset produces identical timestamps
DEMO_ANCHOR_TIME = datetime(2026, 11, 15, 14, 0, 0, tzinfo=timezone.utc)


def _wipe_demo_database(db: Session) -> None:
    """Delete all rows in the isolated demo database in foreign-key-safe order."""
    db.execute(delete(InvestigationNoteRecord))
    db.execute(delete(InvestigationRecord))
    db.execute(delete(RolloutLifecycleTransitionRecord))
    db.execute(delete(GuardStateRecord))
    db.execute(delete(RolloutRecord))
    db.execute(delete(ChronicleEventRecord))
    db.execute(delete(FlagsmithSnapshotRecord))
    db.execute(delete(FlagsmithIntegration))
    db.execute(delete(PrometheusIntegration))
    db.execute(delete(AdminSession))
    db.execute(delete(AdminUser))
    db.commit()


def _seed_demo_users(db: Session) -> Dict[str, AdminUser]:
    """Create deterministic synthetic demo team accounts (non-loginable locked hashes)."""
    specs = [
        ("demo_admin_elena", "Elena Vance (Demo - Platform Governance)", UserRole.ADMIN.value),
        ("demo_op_marcus", "Marcus Chen (Demo - SRE Lead)", UserRole.OPERATOR.value),
        ("demo_dev_priya", "Priya Nair (Demo - Checkout Team)", UserRole.DEVELOPER.value),
        ("demo_op_liam", "Liam O'Connor (Demo - Release Engineering)", UserRole.OPERATOR.value),
    ]
    users: Dict[str, AdminUser] = {}
    for idx, (username, full_name, role) in enumerate(specs):
        u = AdminUser(
            username=username,
            email=None,  # Strict data minimization: no real emails
            password_hash="!DEMO_LOCKED_NON_LOGINABLE_ACCOUNT!",
            role=role,
            is_active=True,
            full_name=full_name,
            created_at=DEMO_ANCHOR_TIME - timedelta(days=30 - idx),
            updated_at=DEMO_ANCHOR_TIME - timedelta(days=30 - idx),
        )
        db.add(u)
        users[username] = u
    db.commit()
    return users


def _seed_demo_integrations(
    db: Session,
    *,
    prometheus_connected: bool = True,
    project_name: str = "E-Commerce Core (Demo)",
    environment_name: str = "production",
) -> FlagsmithSnapshotRecord:
    """Seed synthetic Flagsmith & Prometheus integration status and a synthetic snapshot."""
    fs = FlagsmithIntegration(
        singleton_lock=1,
        api_url="https://demo-flagsmith.local/api/v1",
        encrypted_master_api_key="DEMO_SYNTHETIC_KEY_DO_NOT_USE",
        master_api_key_last_four="DEMO",
        status="CONNECTED",
        selected_project_id=101,
        selected_project_name=project_name,
        selected_environment_id=201,
        selected_environment_name=environment_name,
        last_connection_test_at=DEMO_ANCHOR_TIME - timedelta(minutes=10),
        last_connection_test_success=True,
        last_successful_connection_at=DEMO_ANCHOR_TIME - timedelta(minutes=10),
        last_snapshot_retrieval_at=DEMO_ANCHOR_TIME - timedelta(minutes=10),
        created_at=DEMO_ANCHOR_TIME - timedelta(days=7),
        updated_at=DEMO_ANCHOR_TIME - timedelta(minutes=10),
    )
    db.add(fs)

    prom = PrometheusIntegration(
        singleton_lock=1,
        api_url="http://demo-prometheus.local:9090",
        auth_type="NONE",
        verify_tls=False,
        status="CONNECTED" if prometheus_connected else "DISCONNECTED",
        metric_mappings={
            "feature_evaluations": "rampart_feature_evaluations_total",
            "http_requests": "rampart_http_requests_total",
            "http_duration": "rampart_http_request_duration_seconds_bucket",
            "source": "DEMO_SYNTHETIC",
        },
        last_connection_test_at=DEMO_ANCHOR_TIME - timedelta(minutes=5),
        last_connection_test_success=prometheus_connected,
        last_connection_test_error=None if prometheus_connected else "Demo: Missing required latency_p95 metric series",
        last_successful_connection_at=(DEMO_ANCHOR_TIME - timedelta(minutes=5)) if prometheus_connected else None,
        created_at=DEMO_ANCHOR_TIME - timedelta(days=7),
        updated_at=DEMO_ANCHOR_TIME - timedelta(minutes=5),
    )
    db.add(prom)

    snap = FlagsmithSnapshotRecord(
        snapshot_id="demo-snap-001",
        project_id=101,
        project_name=project_name,
        environment_id=201,
        environment_name=environment_name,
        fingerprint="demo-fp-8a91c2e4f01b",
        completeness="COMPLETE",
        is_trusted=True,
        provenance="SYNTHETIC_FIXTURE",
        integration_id=1,
        features_count=6,
        feature_states_count=6,
        segments_count=2,
        feature_segments_count=2,
        issues=[],
        normalized_snapshot={
            "provenance": "SYNTHETIC_FIXTURE",
            "project_name": project_name,
            "environment_name": environment_name,
            "features": {},
        },
        retrieved_at=DEMO_ANCHOR_TIME - timedelta(minutes=10),
        created_at=DEMO_ANCHOR_TIME - timedelta(minutes=10),
    )
    db.add(snap)
    db.commit()
    return snap


def _build_rollout_with_engines(
    db: Session,
    chronicle: ChronicleService,
    *,
    rollout_id: str,
    feature_name: str,
    environment: str,
    experiment_id: str,
    snapshot_id: str,
    lifecycle_status: str,
    treatment_pct: float,
    users: Dict[str, AdminUser],
    transitions: List[tuple[str, str, str, str, int]],
    verified_metrics: Dict[str, ReadinessStatus],
    strict_readiness: bool = False,
    observations: Optional[List[NormalizedObservation]] = None,
    created_offset_hours: int = 4,
) -> RolloutRecord:
    """Create a deterministic rollout evaluated by real GateEngine, GuardEngine, and ChronicleService."""
    control_pct = round(100.0 - treatment_pct, 2)
    allocations = [
        VariantAllocation(variant="control", percentage=control_pct),
        VariantAllocation(variant="treatment", percentage=treatment_pct),
    ]
    policy = GuardPolicy()
    config = RolloutConfig(
        feature_name=feature_name,
        environment=environment,
        experiment_id=experiment_id,
        control_variant="control",
        treatment_variants=["treatment"],
        variant_allocations=allocations,
        guard_policy=policy,
        required_metrics=["error_rate", "latency_p95"],
        minimum_traffic_per_window=2500,
        config_version="1.0.0",
    )

    gate_time = DEMO_ANCHOR_TIME - timedelta(hours=created_offset_hours)
    gate_engine = GateEngine(strict_readiness=strict_readiness)
    gate_assessment = gate_engine.evaluate(
        config=config,
        verified_metrics=verified_metrics,
        now=gate_time,
    )

    stream_key = f"{environment}:{feature_name}"
    db.commit()
    chronicle.record_gate_assessment(
        assessment=gate_assessment,
        environment=environment,
        stream_key=stream_key,
        rollout_id=rollout_id,
        event_timestamp=gate_time,
    )

    guard_engine = GuardEngine(policy=policy)
    guard_state = GuardState(
        feature_name=feature_name,
        experiment_id=experiment_id,
    )
    last_guard_assessment = None
    for obs in observations or []:
        assessment, guard_state = guard_engine.evaluate(obs, guard_state)
        last_guard_assessment = assessment
        chronicle.record_guard_assessment(
            assessment=assessment,
            observation=obs,
            guard_policy=policy,
            environment=environment,
            stream_key=stream_key,
            rollout_id=rollout_id,
            event_timestamp=obs.evaluated_at,
            evidence_kind=EvidenceKind.SIMULATED,
        )

    created_at = DEMO_ANCHOR_TIME - timedelta(hours=created_offset_hours + 1)
    updated_at = (
        last_guard_assessment.evaluated_at
        if last_guard_assessment is not None
        else gate_time
    )

    record = RolloutRecord(
        rollout_id=rollout_id,
        feature_name=feature_name,
        environment=environment,
        experiment_id=experiment_id,
        snapshot_id=snapshot_id,
        status=lifecycle_status,
        is_experiment=True,
        rollout_type="CANARY" if treatment_pct < 100.0 else "MULTIVARIATE",
        control_variant="control",
        treatment_variants=["treatment"],
        variant_allocations=[a.model_dump() for a in allocations],
        guard_policy=policy.model_dump(mode="json"),
        required_metrics=["error_rate", "latency_p95"],
        minimum_traffic_per_window=2500,
        config_version="1.0.0",
        config_fingerprint=gate_assessment.config_fingerprint,
        last_gate_status=gate_assessment.status.value,
        last_gate_assessment=gate_assessment.model_dump(mode="json"),
        last_guard_status=last_guard_assessment.status.value if last_guard_assessment else None,
        last_guard_recommendation=(
            last_guard_assessment.recommendation.value if last_guard_assessment else None
        ),
        last_guard_assessment=(
            last_guard_assessment.model_dump(mode="json") if last_guard_assessment else None
        ),
        created_at=created_at,
        updated_at=updated_at,
    )
    db.add(record)
    db.flush()

    if last_guard_assessment is not None:
        gs_rec = GuardStateRecord(
            rollout_id=rollout_id,
            feature_name=feature_name,
            experiment_id=experiment_id,
            current_status=guard_state.current_status.value,
            consecutive_breaches=guard_state.consecutive_breaches,
            consecutive_recoveries=guard_state.consecutive_recoveries,
            last_recommendation=last_guard_assessment.recommendation.value,
            last_evaluated_at=last_guard_assessment.evaluated_at,
            state_payload=guard_state.to_dict(),
        )
        db.add(gs_rec)

    for from_s, to_s, actor_key, reason, minutes_ago in transitions:
        actor = users[actor_key]
        ts = DEMO_ANCHOR_TIME - timedelta(minutes=minutes_ago)
        tr = RolloutLifecycleTransitionRecord(
            rollout_id=rollout_id,
            from_state=from_s,
            to_state=to_s,
            actor_id=actor.id,
            actor_username=actor.username,
            reason=reason,
            created_at=ts,
        )
        db.add(tr)

    # Commit relational records before ChronicleRepository opens its own session
    # so file-backed SQLite never encounters a cross-session write lock.
    db.commit()

    for from_s, to_s, actor_key, reason, minutes_ago in transitions:
        actor = users[actor_key]
        ts = DEMO_ANCHOR_TIME - timedelta(minutes=minutes_ago)
        action_type = (
            EventType.ROLLOUT_PAUSE_REQUESTED
            if to_s == "PAUSED"
            else EventType.OPERATOR_APPROVED_ACTION
        )
        chronicle.record_operator_action(
            action_type=action_type,
            environment=environment,
            feature_name=feature_name,
            operator_role=f"{actor.role} ({actor.username})",
            reason=reason,
            experiment_id=experiment_id,
            rollout_id=rollout_id,
            metadata={"from_state": from_s, "to_state": to_s, "demo_attribution": True},
            event_timestamp=ts,
        )

    return record


def _obs(
    feature_name: str,
    experiment_id: str,
    *,
    minutes_ago: int,
    ctrl_samples: int,
    trt_samples: int,
    ctrl_errors: int,
    trt_errors: int,
    ctrl_p95: float,
    trt_p95: float,
) -> NormalizedObservation:
    end = DEMO_ANCHOR_TIME - timedelta(minutes=minutes_ago)
    start = end - timedelta(minutes=5)
    return NormalizedObservation(
        feature_name=feature_name,
        experiment_id=experiment_id,
        control_variant="control",
        treatment_variant="treatment",
        window_start=start,
        window_end=end,
        evaluated_at=end,
        control_sample_count=ctrl_samples,
        treatment_sample_count=trt_samples,
        control_error_count=ctrl_errors,
        treatment_error_count=trt_errors,
        control_p95_latency_ms=ctrl_p95,
        treatment_p95_latency_ms=trt_p95,
        data_freshness_seconds=12.0,
        source="demo_synthetic",
    )


def seed_demo_scenario(scenario_id: str, target_engine: Engine) -> None:
    """Wipe `target_engine` and deterministically seed the requested scenario."""
    Base.metadata.create_all(bind=target_engine)
    SessionFactory = sessionmaker(bind=target_engine, autoflush=False, expire_on_commit=False)

    with SessionFactory() as db:
        _wipe_demo_database(db)
        users = _seed_demo_users(db)
        chronicle_repo = ChronicleRepository(session_factory=SessionFactory)
        chronicle = ChronicleService(repository=chronicle_repo)

        if scenario_id == "healthy_canary":
            snap = _seed_demo_integrations(db, project_name="E-Commerce Core (Demo)")
            _build_rollout_with_engines(
                db,
                chronicle,
                rollout_id="demo-rollout-healthy-canary",
                feature_name="checkout_one_click_v2",
                environment="production",
                experiment_id="exp-demo-healthy-canary",
                snapshot_id=snap.snapshot_id,
                lifecycle_status="ACTIVE",
                treatment_pct=10.0,
                users=users,
                transitions=[
                    ("DRAFT", "GATE_EVALUATED", "demo_dev_priya", "[DEMO] Submitted 10% canary config for Gate validation", 180),
                    ("GATE_EVALUATED", "ACTIVE", "demo_op_marcus", "[DEMO] Approved 10% canary activation after READY Gate check", 120),
                ],
                verified_metrics={
                    "error_rate": ReadinessStatus.AVAILABLE,
                    "latency_p95": ReadinessStatus.AVAILABLE,
                },
                observations=[
                    _obs(
                        "checkout_one_click_v2",
                        "exp-demo-healthy-canary",
                        minutes_ago=5,
                        ctrl_samples=4500,
                        trt_samples=500,
                        ctrl_errors=18,
                        trt_errors=2,
                        ctrl_p95=142.0,
                        trt_p95=138.0,
                    )
                ],
            )

        elif scenario_id == "critical_incident":
            snap = _seed_demo_integrations(db, project_name="Payments Platform (Demo)")
            feat = "payment_gateway_v4_routing"
            exp = "exp-demo-critical-incident"
            _build_rollout_with_engines(
                db,
                chronicle,
                rollout_id="demo-rollout-critical-incident",
                feature_name=feat,
                environment="production",
                experiment_id=exp,
                snapshot_id=snap.snapshot_id,
                lifecycle_status="ACTIVE",
                treatment_pct=20.0,
                users=users,
                transitions=[
                    ("DRAFT", "GATE_EVALUATED", "demo_dev_priya", "[DEMO] Submitted payment routing rollout", 240),
                    ("GATE_EVALUATED", "ACTIVE", "demo_op_marcus", "[DEMO] Enabled 20% canary in production", 180),
                ],
                verified_metrics={
                    "error_rate": ReadinessStatus.AVAILABLE,
                    "latency_p95": ReadinessStatus.AVAILABLE,
                },
                observations=[
                    _obs(feat, exp, minutes_ago=10, ctrl_samples=4000, trt_samples=1000, ctrl_errors=20, trt_errors=64, ctrl_p95=145.0, trt_p95=360.0),
                    _obs(feat, exp, minutes_ago=5, ctrl_samples=4000, trt_samples=1000, ctrl_errors=20, trt_errors=68, ctrl_p95=144.0, trt_p95=382.0),
                ],
            )
            marcus = users["demo_op_marcus"]
            priya = users["demo_dev_priya"]
            inv = InvestigationRecord(
                investigation_id="demo-inv-critical-01",
                rollout_id="demo-rollout-critical-incident",
                finding_key="error_rate_critical",
                title="[DEMO] Critical error rate & latency spike on payment_gateway_v4_routing",
                description="Simulated treatment error rate reached 6.80% vs 0.50% control across 2 consecutive evaluation windows.",
                severity="CRITICAL",
                status="INVESTIGATING",
                assignee_id=marcus.id,
                created_by_id=priya.id,
                occurrence_count=2,
                first_seen_at=DEMO_ANCHOR_TIME - timedelta(minutes=10),
                last_seen_at=DEMO_ANCHOR_TIME - timedelta(minutes=5),
                created_at=DEMO_ANCHOR_TIME - timedelta(minutes=10),
                updated_at=DEMO_ANCHOR_TIME - timedelta(minutes=3),
            )
            db.add(inv)
            db.flush()
            note = InvestigationNoteRecord(
                note_id="demo-note-critical-01",
                investigation_id=inv.investigation_id,
                author_id=marcus.id,
                content="[DEMO] Triage started: payment upstream timeout correlated with treatment cohort. Preparing Flagsmith rollback.",
                created_at=DEMO_ANCHOR_TIME - timedelta(minutes=3),
            )
            db.add(note)
            db.commit()
            chronicle.record_incident_event(
                event_type=EventType.INCIDENT_OPENED,
                incident_id=inv.investigation_id,
                environment="production",
                feature_name=feat,
                experiment_id=exp,
                rollout_id="demo-rollout-critical-incident",
                payload={"severity": "CRITICAL", "assignee": marcus.username, "demo_attribution": True},
                event_timestamp=DEMO_ANCHOR_TIME - timedelta(minutes=9),
            )

        elif scenario_id == "gate_blocked":
            snap = _seed_demo_integrations(
                db,
                prometheus_connected=False,
                project_name="Pricing Engine (Demo)",
            )
            _build_rollout_with_engines(
                db,
                chronicle,
                rollout_id="demo-rollout-gate-blocked",
                feature_name="dynamic_pricing_ml_v3",
                environment="production",
                experiment_id="exp-demo-gate-blocked",
                snapshot_id=snap.snapshot_id,
                lifecycle_status="GATE_EVALUATED",
                treatment_pct=15.0,
                users=users,
                transitions=[
                    ("DRAFT", "GATE_EVALUATED", "demo_dev_priya", "[DEMO] Submitted dynamic pricing config for Gate check", 45),
                ],
                verified_metrics={
                    "error_rate": ReadinessStatus.UNVERIFIED,
                    "latency_p95": ReadinessStatus.MISSING,
                },
                strict_readiness=True,
                observations=[],
            )

        elif scenario_id == "insufficient_evidence":
            snap = _seed_demo_integrations(db, project_name="Discovery & Search (Demo)")
            feat = "ai_search_reranker"
            exp = "exp-demo-insufficient-evidence"
            _build_rollout_with_engines(
                db,
                chronicle,
                rollout_id="demo-rollout-insufficient-evidence",
                feature_name=feat,
                environment="production",
                experiment_id=exp,
                snapshot_id=snap.snapshot_id,
                lifecycle_status="ACTIVE",
                treatment_pct=5.0,
                users=users,
                transitions=[
                    ("DRAFT", "GATE_EVALUATED", "demo_dev_priya", "[DEMO] Submitted 5% search reranker config", 90),
                    ("GATE_EVALUATED", "ACTIVE", "demo_op_liam", "[DEMO] Activated 5% canary in low-traffic window", 60),
                ],
                verified_metrics={
                    "error_rate": ReadinessStatus.AVAILABLE,
                    "latency_p95": ReadinessStatus.AVAILABLE,
                },
                observations=[
                    _obs(feat, exp, minutes_ago=5, ctrl_samples=180, trt_samples=12, ctrl_errors=1, trt_errors=0, ctrl_p95=95.0, trt_p95=92.0),
                ],
            )

        elif scenario_id == "governance_accountability":
            snap = _seed_demo_integrations(db, project_name="Risk & Compliance (Demo)")
            feat = "fraud_scoring_threshold_v2"
            exp = "exp-demo-governance"
            _build_rollout_with_engines(
                db,
                chronicle,
                rollout_id="demo-rollout-governance",
                feature_name=feat,
                environment="production",
                experiment_id=exp,
                snapshot_id=snap.snapshot_id,
                lifecycle_status="ACTIVE",
                treatment_pct=10.0,
                users=users,
                transitions=[
                    ("DRAFT", "GATE_EVALUATED", "demo_dev_priya", "[DEMO] Submitted rollout configuration for Gate verification", 240),
                    ("GATE_EVALUATED", "ACTIVE", "demo_op_marcus", "[DEMO] Approved by SRE Governance Review; 10% canary enabled", 180),
                    ("ACTIVE", "PAUSED", "demo_op_liam", "[DEMO] Paused for scheduled compliance audit checkpoint", 120),
                    ("PAUSED", "ACTIVE", "demo_admin_elena", "[DEMO] Compliance sign-off recorded; resumed 10% canary", 60),
                ],
                verified_metrics={
                    "error_rate": ReadinessStatus.AVAILABLE,
                    "latency_p95": ReadinessStatus.AVAILABLE,
                },
                observations=[
                    _obs(feat, exp, minutes_ago=5, ctrl_samples=3200, trt_samples=355, ctrl_errors=10, trt_errors=1, ctrl_p95=112.0, trt_p95=110.0),
                ],
            )
            elena = users["demo_admin_elena"]
            marcus = users["demo_op_marcus"]
            priya = users["demo_dev_priya"]
            inv = InvestigationRecord(
                investigation_id="demo-inv-gov-01",
                rollout_id="demo-rollout-governance",
                finding_key="governance_audit_checkpoint",
                title="[DEMO] Scheduled compliance & latency verification review",
                description="Simulated governance checkpoint verifying attribution and latency parity before scaling past 10%.",
                severity="INFO",
                status="RESOLVED",
                assignee_id=marcus.id,
                created_by_id=priya.id,
                resolution_reason="[DEMO] Verified parity and signed off by demo Platform Governance.",
                occurrence_count=1,
                first_seen_at=DEMO_ANCHOR_TIME - timedelta(minutes=125),
                last_seen_at=DEMO_ANCHOR_TIME - timedelta(minutes=65),
                created_at=DEMO_ANCHOR_TIME - timedelta(minutes=125),
                updated_at=DEMO_ANCHOR_TIME - timedelta(minutes=60),
                resolved_at=DEMO_ANCHOR_TIME - timedelta(minutes=60),
            )
            db.add(inv)
            db.flush()
            db.add(
                InvestigationNoteRecord(
                    note_id="demo-note-gov-01",
                    investigation_id=inv.investigation_id,
                    author_id=elena.id,
                    content="[DEMO] Audit sign-off complete. Attribution verified across Developer, Operator, and Admin roles.",
                    created_at=DEMO_ANCHOR_TIME - timedelta(minutes=60),
                )
            )

        elif scenario_id == "completed_rollout":
            snap = _seed_demo_integrations(db, project_name="E-Commerce Core (Demo)")
            feat = "modern_cart_drawer"
            exp = "exp-demo-completed"
            _build_rollout_with_engines(
                db,
                chronicle,
                rollout_id="demo-rollout-completed",
                feature_name=feat,
                environment="production",
                experiment_id=exp,
                snapshot_id=snap.snapshot_id,
                lifecycle_status="COMPLETED",
                treatment_pct=100.0,
                users=users,
                transitions=[
                    ("DRAFT", "GATE_EVALUATED", "demo_dev_priya", "[DEMO] Submitted modern_cart_drawer for Gate validation", 480),
                    ("GATE_EVALUATED", "ACTIVE", "demo_op_marcus", "[DEMO] Canary started at 25% treatment", 360),
                    ("ACTIVE", "COMPLETED", "demo_admin_elena", "[DEMO] Promoted to 100% and marked COMPLETED after sustained healthy telemetry", 30),
                ],
                verified_metrics={
                    "error_rate": ReadinessStatus.AVAILABLE,
                    "latency_p95": ReadinessStatus.AVAILABLE,
                },
                observations=[
                    _obs(feat, exp, minutes_ago=35, ctrl_samples=12000, trt_samples=12500, ctrl_errors=36, trt_errors=35, ctrl_p95=88.0, trt_p95=85.0),
                ],
                created_offset_hours=8,
            )

        elif scenario_id == "multiple_active":
            snap = _seed_demo_integrations(db, project_name="RAMPART Fleet (Demo)")
            marcus = users["demo_op_marcus"]
            liam = users["demo_op_liam"]
            priya = users["demo_dev_priya"]

            # 1. Healthy
            _build_rollout_with_engines(
                db,
                chronicle,
                rollout_id="demo-rollout-multi-healthy",
                feature_name="express_apple_pay",
                environment="production",
                experiment_id="exp-demo-multi-healthy",
                snapshot_id=snap.snapshot_id,
                lifecycle_status="ACTIVE",
                treatment_pct=25.0,
                users=users,
                transitions=[
                    ("DRAFT", "GATE_EVALUATED", "demo_dev_priya", "[DEMO] Payments team submitted express_apple_pay", 200),
                    ("GATE_EVALUATED", "ACTIVE", "demo_op_marcus", "[DEMO] Activated 25% canary", 150),
                ],
                verified_metrics={"error_rate": ReadinessStatus.AVAILABLE, "latency_p95": ReadinessStatus.AVAILABLE},
                observations=[
                    _obs("express_apple_pay", "exp-demo-multi-healthy", minutes_ago=5, ctrl_samples=6000, trt_samples=2000, ctrl_errors=18, trt_errors=5, ctrl_p95=120.0, trt_p95=118.0),
                ],
            )

            # 2. Warning / At Risk (latency drift)
            _build_rollout_with_engines(
                db,
                chronicle,
                rollout_id="demo-rollout-multi-warning",
                feature_name="personalized_recs_v3",
                environment="production",
                experiment_id="exp-demo-multi-warning",
                snapshot_id=snap.snapshot_id,
                lifecycle_status="ACTIVE",
                treatment_pct=15.0,
                users=users,
                transitions=[
                    ("DRAFT", "GATE_EVALUATED", "demo_dev_priya", "[DEMO] Discovery team submitted personalized_recs_v3", 160),
                    ("GATE_EVALUATED", "ACTIVE", "demo_op_liam", "[DEMO] Activated 15% canary", 110),
                ],
                verified_metrics={"error_rate": ReadinessStatus.AVAILABLE, "latency_p95": ReadinessStatus.AVAILABLE},
                observations=[
                    _obs("personalized_recs_v3", "exp-demo-multi-warning", minutes_ago=5, ctrl_samples=4200, trt_samples=750, ctrl_errors=16, trt_errors=4, ctrl_p95=140.0, trt_p95=235.0),
                ],
            )
            db.add(
                InvestigationRecord(
                    investigation_id="demo-inv-multi-warn",
                    rollout_id="demo-rollout-multi-warning",
                    finding_key="latency_p95_at_risk",
                    title="[DEMO] Elevated p95 latency (+67%) on personalized_recs_v3",
                    description="Simulated treatment p95 latency rose to 235ms vs 140ms control.",
                    severity="AT_RISK",
                    status="ACKNOWLEDGED",
                    assignee_id=liam.id,
                    created_by_id=priya.id,
                    occurrence_count=1,
                    first_seen_at=DEMO_ANCHOR_TIME - timedelta(minutes=5),
                    last_seen_at=DEMO_ANCHOR_TIME - timedelta(minutes=5),
                    created_at=DEMO_ANCHOR_TIME - timedelta(minutes=5),
                    updated_at=DEMO_ANCHOR_TIME - timedelta(minutes=4),
                )
            )

            # 3. Critical (error spike)
            _build_rollout_with_engines(
                db,
                chronicle,
                rollout_id="demo-rollout-multi-critical",
                feature_name="inventory_reserve_sync",
                environment="production",
                experiment_id="exp-demo-multi-critical",
                snapshot_id=snap.snapshot_id,
                lifecycle_status="ACTIVE",
                treatment_pct=20.0,
                users=users,
                transitions=[
                    ("DRAFT", "GATE_EVALUATED", "demo_dev_priya", "[DEMO] Fulfillment team submitted inventory_reserve_sync", 140),
                    ("GATE_EVALUATED", "ACTIVE", "demo_op_marcus", "[DEMO] Activated 20% canary", 100),
                ],
                verified_metrics={"error_rate": ReadinessStatus.AVAILABLE, "latency_p95": ReadinessStatus.AVAILABLE},
                observations=[
                    _obs("inventory_reserve_sync", "exp-demo-multi-critical", minutes_ago=10, ctrl_samples=3200, trt_samples=800, ctrl_errors=16, trt_errors=42, ctrl_p95=110.0, trt_p95=280.0),
                    _obs("inventory_reserve_sync", "exp-demo-multi-critical", minutes_ago=5, ctrl_samples=3200, trt_samples=800, ctrl_errors=16, trt_errors=44, ctrl_p95=112.0, trt_p95=295.0),
                ],
            )
            db.add(
                InvestigationRecord(
                    investigation_id="demo-inv-multi-crit",
                    rollout_id="demo-rollout-multi-critical",
                    finding_key="error_rate_critical",
                    title="[DEMO] Critical error spike (5.5%) on inventory_reserve_sync",
                    description="Simulated treatment error rate breached critical cap across 2 consecutive windows.",
                    severity="CRITICAL",
                    status="INVESTIGATING",
                    assignee_id=marcus.id,
                    created_by_id=priya.id,
                    occurrence_count=2,
                    first_seen_at=DEMO_ANCHOR_TIME - timedelta(minutes=10),
                    last_seen_at=DEMO_ANCHOR_TIME - timedelta(minutes=5),
                    created_at=DEMO_ANCHOR_TIME - timedelta(minutes=10),
                    updated_at=DEMO_ANCHOR_TIME - timedelta(minutes=2),
                )
            )

            # 4. Insufficient Evidence
            _build_rollout_with_engines(
                db,
                chronicle,
                rollout_id="demo-rollout-multi-insufficient",
                feature_name="dark_mode_checkout_ui",
                environment="production",
                experiment_id="exp-demo-multi-insufficient",
                snapshot_id=snap.snapshot_id,
                lifecycle_status="ACTIVE",
                treatment_pct=5.0,
                users=users,
                transitions=[
                    ("DRAFT", "GATE_EVALUATED", "demo_dev_priya", "[DEMO] Frontend team submitted dark_mode_checkout_ui", 70),
                    ("GATE_EVALUATED", "ACTIVE", "demo_op_liam", "[DEMO] Activated 5% canary", 40),
                ],
                verified_metrics={"error_rate": ReadinessStatus.AVAILABLE, "latency_p95": ReadinessStatus.AVAILABLE},
                observations=[
                    _obs("dark_mode_checkout_ui", "exp-demo-multi-insufficient", minutes_ago=5, ctrl_samples=220, trt_samples=18, ctrl_errors=1, trt_errors=0, ctrl_p95=90.0, trt_p95=89.0),
                ],
            )

        else:
            raise ValueError(f"Unknown demo scenario: {scenario_id!r}")

        db.commit()
