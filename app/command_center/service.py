"""Service layer for RAMPART Command Center aggregations."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.v1.investigations import _serialize_investigation
from app.demo.state import is_demo_mode_active
from app.command_center.schemas import (
    AttentionQueueItem,
    AttentionQueueMetricDetails,
    CommandCenterActivityItem,
    CommandCenterSummaryResponse,
    MonitoringIntegrationHealth,
    RecommendedActionItem,
)
from app.integrations.flagsmith.db_models import FlagsmithIntegration, FlagsmithSnapshotRecord
from app.integrations.prometheus.db_models import PrometheusIntegration
from app.investigations.db_models import InvestigationRecord
from app.rollouts.db_models import GuardStateRecord, RolloutRecord
from app.rollouts.provenance import classify_rollout_provenance
from rampart.chronicle.models import EventType
from rampart.chronicle.repository import ChronicleRepository

logger = logging.getLogger(__name__)


def _gate_status_from_event(event: Any) -> Optional[str]:
    """Classify a Gate Chronicle event without assuming CREATED means READY."""
    event_type = event.event_type.value
    if event_type == EventType.GATE_ASSESSMENT_BLOCKED.value:
        return "BLOCKED"
    if event_type == EventType.GATE_ASSESSMENT_WARNING.value:
        return "WARNING"
    if event_type == EventType.GATE_ASSESSMENT_READY.value:
        return "READY"

    payload = event.payload or {}
    for key in ("overall_status", "status", "decision", "overall_decision"):
        value = payload.get(key)
        if not value:
            continue
        normalized = str(value).upper()
        if "BLOCK" in normalized:
            return "BLOCKED"
        if "WARN" in normalized:
            return "WARNING"
        if "READY" in normalized:
            return "READY"
    return None


class CommandCenterService:
    """Aggregates operational state for the Command Center dashboard."""

    @classmethod
    def get_summary(
        cls,
        db: Session,
        chronicle_repo: ChronicleRepository,
    ) -> CommandCenterSummaryResponse:
        """Calculate operational summary counts, Gate breakdown, and integration health."""
        demo_active = is_demo_mode_active()
        if demo_active:
            from app.demo.seeder import DEMO_ANCHOR_TIME
            now = DEMO_ANCHOR_TIME
        else:
            now = datetime.now(timezone.utc)
        one_day_ago = now - timedelta(hours=24)

        all_rollouts = db.execute(select(RolloutRecord)).scalars().all()
        prov_map = {r.rollout_id: classify_rollout_provenance(r, db) for r in all_rollouts}

        # 1. Operational Active Rollouts: strictly requires ACTIVE lifecycle, excluding demo and test
        active_rollouts_count = sum(
            1
            for r in all_rollouts
            if r.status == "ACTIVE"
            and prov_map[r.rollout_id].provenance_classification not in ("DEMO", "HISTORICAL_TEST")
        )

        demo_rollouts_count = sum(
            1
            for r in all_rollouts
            if prov_map[r.rollout_id].provenance_classification == "DEMO"
        )
        historical_test_rollouts_count = sum(
            1
            for r in all_rollouts
            if prov_map[r.rollout_id].provenance_classification == "HISTORICAL_TEST"
        )
        total_rollouts_count = len(all_rollouts)

        # 2. Needs Attention: Unresolved Critical and Warning investigations
        # Operational health counts strictly exclude demo and historical test records.
        active_inv_stmt = select(InvestigationRecord).where(
            InvestigationRecord.status.not_in(["RESOLVED", "DISMISSED"])
        )
        active_investigations = db.execute(active_inv_stmt).scalars().all()

        live_investigations = []
        demo_investigations = []
        for inv in active_investigations:
            r_prov = prov_map.get(inv.rollout_id)
            if r_prov and r_prov.provenance_classification not in ("DEMO", "HISTORICAL_TEST"):
                live_investigations.append(inv)
            else:
                demo_investigations.append(inv)

        crit_count = sum(1 for inv in live_investigations if inv.severity == "CRITICAL")
        warn_count = sum(1 for inv in live_investigations if inv.severity in ("WARNING", "AT_RISK"))
        info_count = sum(1 for inv in live_investigations if inv.severity in ("INFO", "INFORMATIONAL"))
        needs_attention_count = crit_count + warn_count
        demo_attention_count = len(demo_investigations)

        # 3. Gate Assessments performed in the last 24h
        gate_events = chronicle_repo.list_events(
            event_types=[
                EventType.GATE_ASSESSMENT_CREATED,
                EventType.GATE_ASSESSMENT_READY,
                EventType.GATE_ASSESSMENT_WARNING,
                EventType.GATE_ASSESSMENT_BLOCKED,
            ],
            start_time=one_day_ago,
            end_time=now,
            limit=200,
        )
        # One Gate evaluation emits both a CREATED event and an outcome event.
        # Deduplicate by assessment_id so a single assessment is counted once.
        unique_assessments: Dict[str, Optional[str]] = {}
        anonymous_events = []
        for ev in gate_events:
            assessment_id = (ev.payload or {}).get("assessment_id")
            status = _gate_status_from_event(ev)
            if assessment_id:
                key = str(assessment_id)
                if key not in unique_assessments or unique_assessments[key] is None:
                    unique_assessments[key] = status
            else:
                anonymous_events.append(ev)

        classified_statuses = list(unique_assessments.values()) + [
            _gate_status_from_event(ev) for ev in anonymous_events
        ]

        gate_assessments_24h_count = len(unique_assessments) + len(anonymous_events)
        ready_count = sum(1 for status in classified_statuses if status == "READY")
        gate_warn_count = sum(1 for status in classified_statuses if status == "WARNING")
        blocked_count = sum(1 for status in classified_statuses if status == "BLOCKED")

        # Fallback if no Chronicle events in last 24h: check rollouts updated in 24h
        if gate_assessments_24h_count == 0:
            rollouts_24h = db.execute(
                select(RolloutRecord).where(
                    RolloutRecord.last_gate_status.is_not(None),
                    RolloutRecord.updated_at >= one_day_ago,
                )
            ).scalars().all()
            for r in rollouts_24h:
                gate_assessments_24h_count += 1
                status_str = (r.last_gate_status or "").upper()
                if "BLOCK" in status_str:
                    blocked_count += 1
                elif "READY" in status_str:
                    ready_count += 1
                else:
                    # UNVERIFIED/STALE/MISSING (and any unknown non-ready state)
                    # must never be presented as READY.
                    gate_warn_count += 1

        # 4. Flagsmith Health
        fs_rec = db.execute(select(FlagsmithIntegration)).scalar_one_or_none()
        latest_snap = db.execute(
            select(FlagsmithSnapshotRecord).order_by(FlagsmithSnapshotRecord.created_at.desc()).limit(1)
        ).scalar_one_or_none()

        fs_is_configured = (
            fs_rec is not None
            and bool(fs_rec.encrypted_master_api_key)
            and fs_rec.status != "DISCONNECTED"
        )
        fs_is_connected = fs_is_configured and fs_rec.status == "CONNECTED"
        fs_has_live_snap = (
            latest_snap is not None
            and getattr(latest_snap, "provenance", None) == "FLAGSMITH_LIVE"
            and bool(latest_snap.is_trusted)
        )
        fs_freshness = None
        if latest_snap and latest_snap.retrieved_at and getattr(latest_snap, "provenance", None) == "FLAGSMITH_LIVE":
            retrieved = latest_snap.retrieved_at
            if retrieved.tzinfo is None:
                retrieved = retrieved.replace(tzinfo=timezone.utc)
            fs_freshness = (now - retrieved).total_seconds()

        fs_target_info = None
        if fs_rec and fs_rec.selected_project_name:
            fs_target_info = f"{fs_rec.selected_project_name} ({fs_rec.selected_environment_name or 'default'})"

        flagsmith_health = MonitoringIntegrationHealth(
            is_configured=fs_is_configured,
            is_connected=fs_is_connected,
            status=fs_rec.status if fs_rec else "UNCONFIGURED",
            target_info=fs_target_info,
            last_activity_at=(
                latest_snap.retrieved_at
                if latest_snap and getattr(latest_snap, "provenance", None) == "FLAGSMITH_LIVE"
                else (fs_rec.last_connection_test_at if fs_rec else None)
            ),
            freshness_seconds=fs_freshness,
            has_trusted_evidence=fs_has_live_snap,
            latest_snapshot_provenance=(
                getattr(latest_snap, "provenance", None) if latest_snap else None
            ),
            last_error=fs_rec.last_connection_test_error if fs_rec else None,
        )

        # 5. Prometheus Health
        prom_rec = db.execute(select(PrometheusIntegration)).scalar_one_or_none()
        prom_is_configured = prom_rec is not None
        prom_is_connected = prom_rec is not None and prom_rec.status == "CONNECTED"
        prom_mappings = bool(prom_rec and prom_rec.metric_mappings)
        prom_tested = bool(prom_rec and prom_rec.last_connection_test_success)

        # Check if observations exist in guard_states
        has_obs = db.execute(
            select(func.count(GuardStateRecord.id)).where(GuardStateRecord.last_evaluated_at.is_not(None))
        ).scalar() or 0

        prom_last_activity = None
        if prom_rec:
            prom_last_activity = prom_rec.last_successful_connection_at or prom_rec.last_connection_test_at

        prometheus_health = MonitoringIntegrationHealth(
            is_configured=prom_is_configured,
            is_connected=prom_is_connected,
            status=prom_rec.status if prom_rec else "UNCONFIGURED",
            target_info=prom_rec.api_url if prom_rec else None,
            last_activity_at=prom_last_activity,
            freshness_seconds=None,
            has_trusted_evidence=prom_is_connected and (prom_tested or has_obs > 0),
            last_error=prom_rec.last_connection_test_error if prom_rec else None,
        )

        # 6. Overall Monitoring Status
        if not fs_is_configured and not prom_is_configured:
            monitoring_status = "NOT_CONFIGURED"
            monitoring_label = "Integrations Not Configured"
        elif not fs_is_configured or not prom_is_configured:
            unconfigured = "Flagsmith" if not fs_is_configured else "Prometheus"
            monitoring_status = "PARTIALLY_CONFIGURED"
            monitoring_label = f"{unconfigured} Not Configured"
        elif not fs_is_connected and not prom_is_connected:
            monitoring_status = "BOTH_UNAVAILABLE"
            monitoring_label = "Both Integrations Unavailable"
        elif not fs_is_connected or not prom_is_connected:
            unavailable_name = "Flagsmith" if not fs_is_connected else "Prometheus"
            monitoring_status = "ONE_UNAVAILABLE"
            monitoring_label = f"{unavailable_name} Unavailable"
        elif demo_active:
            monitoring_status = "BOTH_CONNECTED_HEALTHY"
            monitoring_label = "Simulated Demo Integrations"
        elif not fs_has_live_snap or (fs_freshness and fs_freshness > 86400):
            monitoring_status = "DEGRADED"
            monitoring_label = "Flagsmith Evidence Stale"
        elif not prometheus_health.has_trusted_evidence:
            monitoring_status = "DEGRADED"
            monitoring_label = "Prometheus Evidence Insufficient"
        else:
            monitoring_status = "BOTH_CONNECTED_HEALTHY"
            monitoring_label = "Both Connected & Usable"

        return CommandCenterSummaryResponse(
            active_rollouts_count=active_rollouts_count,
            needs_attention_count=needs_attention_count,
            needs_attention_breakdown={
                "CRITICAL": crit_count,
                "WARNING": warn_count,
                "INFO": info_count,
            },
            gate_assessments_24h_count=gate_assessments_24h_count,
            gate_assessments_breakdown={
                "READY": ready_count,
                "WARNING": gate_warn_count,
                "BLOCKED": blocked_count,
            },
            monitoring_status=monitoring_status,
            monitoring_label=monitoring_label,
            flagsmith_health=flagsmith_health,
            prometheus_health=prometheus_health,
            last_refreshed_at=now,
            operating_mode="DEMO" if demo_active else "OPERATIONAL",
            demo_rollouts_count=demo_rollouts_count,
            historical_test_rollouts_count=historical_test_rollouts_count,
            total_rollouts_count=total_rollouts_count,
            demo_attention_count=demo_attention_count,
        )

    @classmethod
    def get_attention_queue(cls, db: Session) -> List[AttentionQueueItem]:
        """Group rollouts that require operational attention with rich evidence details."""
        rollouts = db.execute(
            select(RolloutRecord).order_by(RolloutRecord.created_at.desc())
        ).scalars().all()

        queue_items: List[AttentionQueueItem] = []

        for r in rollouts:
            # Active investigations for this rollout
            invs = db.execute(
                select(InvestigationRecord)
                .where(
                    InvestigationRecord.rollout_id == r.rollout_id,
                    InvestigationRecord.status.not_in(["RESOLVED", "DISMISSED"]),
                )
                .order_by(InvestigationRecord.created_at.desc())
            ).scalars().all()

            guard_status = (r.last_guard_status or "HEALTHY").upper()
            has_breach = guard_status in ("WARNING", "AT_RISK", "CRITICAL")

            # Only include if unresolved investigations exist OR Guard status is in breach
            if not invs and not has_breach:
                continue

            # Project name from snapshot
            project_name = None
            if r.snapshot_id:
                snap = db.execute(
                    select(FlagsmithSnapshotRecord.project_name).where(
                        FlagsmithSnapshotRecord.snapshot_id == r.snapshot_id
                    )
                ).scalar_one_or_none()
                project_name = snap

            # Determine highest severity
            severities = [inv.severity.upper() for inv in invs]
            if guard_status == "CRITICAL" or "CRITICAL" in severities:
                highest_severity = "CRITICAL"
            elif guard_status in ("WARNING", "AT_RISK") or any(s in ("WARNING", "AT_RISK") for s in severities):
                highest_severity = "WARNING"
            else:
                highest_severity = "INFO"

            # Determine investigation workflow status
            statuses = [inv.status.upper() for inv in invs]
            if "OPEN" in statuses:
                investigation_status = "OPEN"
            elif "INVESTIGATING" in statuses:
                investigation_status = "INVESTIGATING"
            elif "ACKNOWLEDGED" in statuses:
                investigation_status = "ACKNOWLEDGED"
            else:
                investigation_status = "UNTRACKED" if has_breach else "RESOLVED"

            # Assigned operator
            assigned_operator = None
            for inv in invs:
                if inv.assignee:
                    assigned_operator = inv.assignee.username
                    break

            # Guard assessment details.
            # Canonical GuardAssessments store `metric_evaluations`; older records
            # used `rule_results`. Read both shapes, but never invent a metric.
            assessment = r.last_guard_assessment or {}
            evaluations = (
                assessment.get("metric_evaluations")
                or assessment.get("rule_results")
                or []
            )
            breached_evaluation = next(
                (
                    ev
                    for ev in evaluations
                    if str(ev.get("severity", "")).upper() in ("WARNING", "AT_RISK", "CRITICAL")
                ),
                None,
            )
            if breached_evaluation is None and evaluations:
                breached_evaluation = evaluations[0]

            main_metric = ""
            obs_val = None
            ctrl_val = None
            trt_val = None
            absolute_difference = None
            relative_difference = None
            configured_threshold = None

            if breached_evaluation:
                main_metric = str(breached_evaluation.get("metric_name") or "")
                trt_val = breached_evaluation.get("treatment_value")
                obs_val = (
                    trt_val
                    if trt_val is not None
                    else breached_evaluation.get("observed_value")
                )
                ctrl_val = breached_evaluation.get("control_value")
                absolute_difference = breached_evaluation.get("absolute_difference")
                relative_difference = breached_evaluation.get("relative_difference")

                triggered_rules = breached_evaluation.get("triggered_rules") or []
                if triggered_rules:
                    configured_threshold = triggered_rules[0].get("threshold")
                if configured_threshold is None:
                    configured_threshold = breached_evaluation.get("threshold")

            # Assessment-level values are the pre-canonical layout; use them only
            # when the per-metric evaluation does not carry its own values.
            if ctrl_val is None:
                ctrl_val = assessment.get("control_value")
            if trt_val is None:
                trt_val = assessment.get("treatment_value")
            if absolute_difference is None:
                absolute_difference = assessment.get("absolute_difference")
            if relative_difference is None:
                relative_difference = assessment.get("relative_difference")

            sample_counts = assessment.get("sample_counts") or {}
            sample_count_control = sample_counts.get("control")
            if sample_count_control is None:
                sample_count_control = assessment.get("sample_count_control")
            sample_count_treatment = sample_counts.get("treatment")
            if sample_count_treatment is None:
                sample_count_treatment = assessment.get("sample_count_treatment")

            # Formatted observed value
            if obs_val is not None:
                if "rate" in main_metric.lower() or "error" in main_metric.lower():
                    obs_val_fmt = f"{obs_val * 100:.2f}%" if obs_val <= 1.0 else f"{obs_val:.2f}%"
                elif "latency" in main_metric.lower() or "duration" in main_metric.lower():
                    obs_val_fmt = f"{obs_val * 1000:.0f}ms" if obs_val < 1.0 else f"{obs_val:.2f}s"
                else:
                    obs_val_fmt = f"{obs_val:.2f}"
            else:
                obs_val_fmt = "Unavailable"

            # Evidence quality and recommendation are only meaningful when the
            # assessment recorded an observation for the evaluated metric. Without
            # one, the panel must not claim strong evidence or a rollback action.
            has_observation = obs_val is not None and bool(main_metric)
            if has_observation:
                evidence_quality = str(assessment.get("evidence_quality") or "INSUFFICIENT").upper()
                guard_recommendation = (
                    r.last_guard_recommendation
                    or assessment.get("recommendation")
                    or "INVESTIGATE"
                )
            else:
                evidence_quality = "INSUFFICIENT"
                guard_recommendation = "INVESTIGATE"

            # Duration sustained breach
            guard_state = db.execute(
                select(GuardStateRecord).where(GuardStateRecord.rollout_id == r.rollout_id)
            ).scalar_one_or_none()

            duration_sustained_breach = None
            if guard_state and guard_state.consecutive_breaches > 0:
                mins = guard_state.consecutive_breaches * 5
                if mins >= 60:
                    duration_sustained_breach = f"{mins // 60}h {mins % 60}m sustained"
                else:
                    duration_sustained_breach = f"{mins}m sustained"

            last_evaluated_at = (
                assessment.get("window_end")
                or (guard_state.last_evaluated_at if guard_state else None)
                or r.updated_at
            )

            # Metric comparison details (omitted entirely when nothing was evaluated)
            metric_details = None
            if breached_evaluation and main_metric:
                metric_details = AttentionQueueMetricDetails(
                    metric_name=main_metric,
                    observed_value=obs_val,
                    observed_value_formatted=obs_val_fmt,
                    control_value=ctrl_val,
                    treatment_value=trt_val,
                    has_valid_comparison=ctrl_val is not None and trt_val is not None,
                    absolute_difference=absolute_difference,
                    relative_difference=relative_difference,
                    sample_count_control=sample_count_control,
                    sample_count_treatment=sample_count_treatment,
                    window_start=assessment.get("window_start"),
                    window_end=assessment.get("window_end"),
                    configured_threshold=configured_threshold,
                    evidence_freshness_seconds=assessment.get("evidence_freshness_seconds"),
                    evidence_quality=evidence_quality,
                    guard_recommendation=guard_recommendation,
                )

            serialized_invs = [_serialize_investigation(inv, db) for inv in invs]
            prov = classify_rollout_provenance(r, db)

            queue_items.append(
                AttentionQueueItem(
                    rollout_id=r.rollout_id,
                    feature_name=r.feature_name,
                    project_name=project_name,
                    environment=r.environment,
                    lifecycle_status=r.status,
                    guard_status=guard_status,
                    investigation_status=investigation_status,
                    highest_severity=highest_severity,
                    main_metric=main_metric,
                    observed_value=obs_val,
                    observed_value_formatted=obs_val_fmt,
                    evidence_quality=evidence_quality,
                    duration_sustained_breach=duration_sustained_breach,
                    last_evaluated_at=last_evaluated_at,
                    assigned_operator=assigned_operator,
                    provenance_classification=prov.provenance_classification,
                    is_synthetic=prov.is_synthetic,
                    is_historical_test=prov.is_historical_test,
                    evidence_kind=prov.guard_evidence_kind,
                    investigations=serialized_invs,
                    metric_details=metric_details,
                )
            )

        # Sort queue: CRITICAL first, then WARNING, then INFO
        severity_order = {"CRITICAL": 0, "WARNING": 1, "INFO": 2}
        queue_items.sort(key=lambda item: (severity_order.get(item.highest_severity, 3), item.feature_name))
        return queue_items

    @classmethod
    def get_activity(
        cls,
        db: Session,
        chronicle_repo: ChronicleRepository,
        hours: int = 24,
    ) -> List[CommandCenterActivityItem]:
        """Retrieve chronological audit activity feed from Chronicle events in the last 24h."""
        if is_demo_mode_active():
            from app.demo.seeder import DEMO_ANCHOR_TIME
            now = DEMO_ANCHOR_TIME
        else:
            now = datetime.now(timezone.utc)
        start_time = now - timedelta(hours=hours)

        relevant_types = [
            EventType.GATE_ASSESSMENT_CREATED,
            EventType.GATE_ASSESSMENT_READY,
            EventType.GATE_ASSESSMENT_WARNING,
            EventType.GATE_ASSESSMENT_BLOCKED,
            EventType.GUARD_ASSESSMENT_CREATED,
            EventType.GUARD_RISK_STATUS_CHANGED,
            EventType.GUARD_RECOMMENDATION_GENERATED,
            EventType.GUARD_EVIDENCE_INSUFFICIENT,
            EventType.GUARD_MONITORING_UNAVAILABLE,
            EventType.INVESTIGATION_CREATED,
            EventType.INVESTIGATION_ACKNOWLEDGED,
            EventType.INVESTIGATION_ASSIGNED,
            EventType.INVESTIGATION_NOTE_ADDED,
            EventType.INVESTIGATION_STATUS_CHANGED,
            EventType.INVESTIGATION_RESOLVED,
            EventType.INVESTIGATION_DISMISSED,
            EventType.ROLLOUT_LIFECYCLE_TRANSITION,
            EventType.ROLLOUT_CREATED,
            EventType.ROLLOUT_STARTED,
            EventType.ROLLOUT_PAUSED,
            EventType.ROLLOUT_CONFIG_VALIDATED,
        ]

        events = chronicle_repo.list_events(
            event_types=relevant_types,
            start_time=start_time,
            end_time=now,
            limit=50,
            ascending=False,
        )

        activity_items: List[CommandCenterActivityItem] = []

        for ev in events:
            p = ev.payload or {}
            ev_type = ev.event_type.value
            feat = ev.feature_name or p.get("feature_name")
            rollout_id = ev.rollout_id or p.get("rollout_id")
            actor = (
                p.get("actor_username")
                or p.get("author_username")
                or p.get("assigned_by")
                or p.get("resolved_by")
                or p.get("dismissed_by")
                or p.get("acknowledged_by")
            )

            # Build human-readable operational description
            if ev_type == EventType.INVESTIGATION_CREATED.value:
                desc = f"Investigation opened: {p.get('title', 'telemetry breach detected')}"
            elif ev_type == EventType.INVESTIGATION_ACKNOWLEDGED.value:
                desc = f"Investigation acknowledged by {actor or 'operator'}"
            elif ev_type == EventType.INVESTIGATION_ASSIGNED.value:
                action = p.get("action", "assigned")
                if action == "UNASSIGNED":
                    desc = f"Investigation unassigned by {actor or 'operator'}"
                else:
                    desc = f"Investigation assigned to user ID {p.get('new_assignee_id')} by {actor or 'operator'}"
            elif ev_type == EventType.INVESTIGATION_NOTE_ADDED.value:
                desc = f"Operational note added by {actor or 'engineer'}"
            elif ev_type == EventType.INVESTIGATION_STATUS_CHANGED.value:
                desc = f"Investigation status transitioned to {p.get('to_status', 'updated')} by {actor or 'operator'}"
            elif ev_type == EventType.INVESTIGATION_RESOLVED.value:
                desc = f"Investigation resolved: {p.get('reason', 'remedied')} by {actor or 'operator'}"
            elif ev_type == EventType.INVESTIGATION_DISMISSED.value:
                desc = f"Investigation dismissed: {p.get('reason', 'dismissed')} by {actor or 'operator'}"
            elif ev_type == EventType.ROLLOUT_LIFECYCLE_TRANSITION.value:
                desc = f"Lifecycle transitioned: {p.get('from_state', '')} → {p.get('to_state', '')}"
            elif ev_type == EventType.ROLLOUT_CREATED.value:
                desc = f"Rollout created for {feat or 'feature'} in {ev.environment}"
            elif ev_type in (
                EventType.GATE_ASSESSMENT_CREATED.value,
                EventType.GATE_ASSESSMENT_READY.value,
                EventType.GATE_ASSESSMENT_WARNING.value,
                EventType.GATE_ASSESSMENT_BLOCKED.value,
            ):
                decision = p.get("decision") or p.get("overall_decision") or ev_type.split("_")[-1]
                desc = f"Gate pre-rollout validation executed: {decision}"
            elif ev_type in (
                EventType.GUARD_ASSESSMENT_CREATED.value,
                EventType.GUARD_RISK_STATUS_CHANGED.value,
                EventType.GUARD_RECOMMENDATION_GENERATED.value,
            ):
                rec = p.get("recommendation", "PROCEED")
                desc = f"Guard telemetry evaluated: recommendation {rec}"
            elif ev_type == EventType.ROLLOUT_CONFIG_VALIDATED.value:
                desc = f"Configuration snapshot validated ({p.get('features_count', 0)} flags)"
            else:
                desc = f"Operational event: {ev_type}"

            activity_items.append(
                CommandCenterActivityItem(
                    event_id=ev.event_id,
                    event_type=ev_type,
                    description=desc,
                    feature_name=feat,
                    rollout_id=rollout_id,
                    actor_username=actor,
                    timestamp=ev.event_timestamp,
                    evidence_kind=ev.evidence_kind.value,
                )
            )

        return activity_items

    @classmethod
    def get_recommended_actions(
        cls,
        db: Session,
        user_role: str,
    ) -> List[RecommendedActionItem]:
        """Generate verified, actionable recommendations based on actual system state and user role."""
        recommendations: List[RecommendedActionItem] = []
        user_role_upper = user_role.upper()

        # 1. Check for Active CRITICAL Investigations
        crit_invs = db.execute(
            select(InvestigationRecord)
            .where(
                InvestigationRecord.status.not_in(["RESOLVED", "DISMISSED"]),
                InvestigationRecord.severity == "CRITICAL",
            )
            .limit(2)
        ).scalars().all()

        for inv in crit_invs:
            recommendations.append(
                RecommendedActionItem(
                    id=f"rec-crit-{inv.investigation_id}",
                    title=f"Investigate Critical Finding: {inv.title}",
                    reason="Active canary is breaching safety thresholds; immediate review required.",
                    target=f"Rollout {inv.rollout_id}",
                    evidence=f"Finding '{inv.finding_key}' is in {inv.status} state with {inv.occurrence_count} occurrences.",
                    action_type="NAVIGATE",
                    action_url=f"/app/rollouts/{inv.rollout_id}?tab=investigations",
                    action_label="Review Investigation",
                    severity="CRITICAL",
                    required_role="DEVELOPER",
                )
            )

        # 2. Check for Unassigned Active Investigations (Operators/Admins only)
        if user_role_upper in ("ADMIN", "OPERATOR"):
            unassigned_invs = db.execute(
                select(InvestigationRecord)
                .where(
                    InvestigationRecord.status.not_in(["RESOLVED", "DISMISSED"]),
                    InvestigationRecord.assignee_id.is_(None),
                )
                .limit(2)
            ).scalars().all()

            for inv in unassigned_invs:
                recommendations.append(
                    RecommendedActionItem(
                        id=f"rec-unassigned-{inv.investigation_id}",
                        title=f"Assign Owner to: {inv.title}",
                        reason="Unresolved finding has no designated operator owner.",
                        target=f"Rollout {inv.rollout_id}",
                        evidence=f"Active since {inv.first_seen_at.strftime('%Y-%m-%d %H:%M UTC')}.",
                        action_type="NAVIGATE",
                        action_url=f"/app/rollouts/{inv.rollout_id}?tab=investigations",
                        action_label="Assign Operator",
                        severity="WARNING",
                        required_role="OPERATOR",
                    )
                )

        # 3. Check for DRAFT rollouts without Gate pre-validation (Operators/Admins only)
        if user_role_upper in ("ADMIN", "OPERATOR"):
            draft_rollouts = db.execute(
                select(RolloutRecord)
                .where(
                    RolloutRecord.status == "DRAFT",
                    RolloutRecord.last_gate_status.is_(None),
                )
                .limit(2)
            ).scalars().all()

            for r in draft_rollouts:
                recommendations.append(
                    RecommendedActionItem(
                        id=f"rec-gate-{r.rollout_id}",
                        title=f"Run Gate Validation: {r.feature_name}",
                        reason="Rollout is drafted but has not completed deterministic pre-flight checks.",
                        target=f"Rollout {r.rollout_id}",
                        evidence="6 deterministic scenarios required before canary promotion can be safely activated.",
                        action_type="NAVIGATE",
                        action_url=f"/app/gate?rollout={r.rollout_id}",
                        action_label="Execute Gate Check",
                        severity="WARNING",
                        required_role="OPERATOR",
                    )
                )

        # 4. Check Flagsmith configuration & snapshots (Admins only)
        if user_role_upper == "ADMIN":
            fs = db.execute(select(FlagsmithIntegration)).scalar_one_or_none()
            if not fs:
                recommendations.append(
                    RecommendedActionItem(
                        id="rec-flagsmith-unconfigured",
                        title="Configure Flagsmith Integration",
                        reason="Flagsmith is not configured. Connect your feature flag provider to discover rollouts.",
                        target="Flagsmith Integration",
                        evidence="No Flagsmith API key configured.",
                        action_type="NAVIGATE",
                        action_url="/app/settings",
                        action_label="Configure Flagsmith",
                        severity="INFO",
                        required_role="ADMIN",
                    )
                )
            elif fs.status != "CONNECTED":
                recommendations.append(
                    RecommendedActionItem(
                        id="rec-flagsmith-disconnected",
                        title="Verify Flagsmith Connection",
                        reason="Flagsmith integration status is not connected.",
                        target="Flagsmith Integration",
                        evidence=fs.last_connection_test_error or f"Status is {fs.status}.",
                        action_type="NAVIGATE",
                        action_url="/app/settings",
                        action_label="Verify Connection",
                        severity="WARNING",
                        required_role="ADMIN",
                    )
                )
            else:
                latest_snap = db.execute(
                    select(FlagsmithSnapshotRecord)
                    .order_by(FlagsmithSnapshotRecord.created_at.desc())
                    .limit(1)
                ).scalar_one_or_none()

                now = datetime.now(timezone.utc)
                if not latest_snap:
                    recommendations.append(
                        RecommendedActionItem(
                            id="rec-flagsmith-missing",
                            title="Retrieve Initial Flagsmith Snapshot",
                            reason="No configuration snapshot exists in Chronicle.",
                            target="Flagsmith Integration",
                            evidence="Gate cannot pre-validate rollouts without a baseline snapshot.",
                            action_type="NAVIGATE",
                            action_url="/app/settings",
                            action_label="Retrieve Snapshot",
                            severity="INFO",
                            required_role="ADMIN",
                        )
                    )
                elif getattr(latest_snap, "provenance", None) != "FLAGSMITH_LIVE":
                    recommendations.append(
                        RecommendedActionItem(
                            id="rec-flagsmith-synthetic",
                            title="Synchronize Live Flagsmith Snapshot",
                            reason="Current snapshot is a synthetic fixture; live production monitoring requires an authentic snapshot.",
                            target="Flagsmith Integration",
                            evidence="Snapshot was generated as an offline/test fixture without live Flagsmith provenance.",
                            action_type="NAVIGATE",
                            action_url="/app/settings",
                            action_label="Retrieve Live Snapshot",
                            severity="WARNING",
                            required_role="ADMIN",
                        )
                    )
                elif not latest_snap.is_trusted or (now - (latest_snap.retrieved_at if latest_snap.retrieved_at.tzinfo else latest_snap.retrieved_at.replace(tzinfo=timezone.utc))).total_seconds() > 86400:
                    recommendations.append(
                        RecommendedActionItem(
                            id="rec-flagsmith-stale",
                            title="Refresh Stale Flagsmith Snapshot",
                            reason="Configuration snapshot is older than 24 hours.",
                            target="Flagsmith Integration",
                            evidence=f"Last snapshot taken at {latest_snap.retrieved_at.strftime('%Y-%m-%d %H:%M UTC')}.",
                            action_type="NAVIGATE",
                            action_url="/app/settings",
                            action_label="Refresh Snapshot",
                            severity="WARNING",
                            required_role="ADMIN",
                        )
                    )

        # 5. Check Prometheus configuration & connection (Admins only)
        if user_role_upper == "ADMIN":
            prom = db.execute(select(PrometheusIntegration)).scalar_one_or_none()
            if not prom:
                recommendations.append(
                    RecommendedActionItem(
                        id="rec-prometheus-unconfigured",
                        title="Configure Prometheus Observability",
                        reason="Prometheus is not configured. Connect your Prometheus metrics server to enable Guard telemetry monitoring.",
                        target="Prometheus Integration",
                        evidence="No Prometheus server configured.",
                        action_type="NAVIGATE",
                        action_url="/app/settings",
                        action_label="Configure Prometheus",
                        severity="INFO",
                        required_role="ADMIN",
                    )
                )
            elif prom.status != "CONNECTED" or prom.last_connection_test_success is False:
                recommendations.append(
                    RecommendedActionItem(
                        id="rec-prometheus-disconnected",
                        title="Restore Prometheus Telemetry Connection",
                        reason="Configured Prometheus endpoint is unreachable or returning errors.",
                        target="Prometheus Integration",
                        evidence=prom.last_connection_test_error or "Prometheus connection test failed.",
                        action_type="NAVIGATE",
                        action_url="/app/settings",
                        action_label="Test Connection",
                        severity="WARNING",
                        required_role="ADMIN",
                    )
                )

        return recommendations
