"""Service layer for RAMPART Command Center aggregations."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.v1.investigations import _serialize_investigation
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
from rampart.chronicle.models import EventType
from rampart.chronicle.repository import ChronicleRepository

logger = logging.getLogger(__name__)


class CommandCenterService:
    """Aggregates operational state for the Command Center dashboard."""

    @classmethod
    def get_summary(
        cls,
        db: Session,
        chronicle_repo: ChronicleRepository,
    ) -> CommandCenterSummaryResponse:
        """Calculate operational summary counts, Gate breakdown, and integration health."""
        now = datetime.now(timezone.utc)
        one_day_ago = now - timedelta(hours=24)

        # 1. Active Rollouts (only explicit ACTIVE state, excluding paused/draft/completed)
        active_rollouts_count = db.execute(
            select(func.count(RolloutRecord.id)).where(RolloutRecord.status == "ACTIVE")
        ).scalar() or 0

        # 2. Needs Attention: Unresolved Critical and Warning investigations
        active_inv_stmt = select(InvestigationRecord).where(
            InvestigationRecord.status.not_in(["RESOLVED", "DISMISSED"])
        )
        active_investigations = db.execute(active_inv_stmt).scalars().all()

        crit_count = sum(1 for inv in active_investigations if inv.severity == "CRITICAL")
        warn_count = sum(1 for inv in active_investigations if inv.severity in ("WARNING", "AT_RISK"))
        info_count = sum(1 for inv in active_investigations if inv.severity in ("INFO", "INFORMATIONAL"))
        needs_attention_count = crit_count + warn_count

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
        gate_assessments_24h_count = len(gate_events)
        ready_count = 0
        gate_warn_count = 0
        blocked_count = 0

        for ev in gate_events:
            ev_type = ev.event_type.value
            decision = ev.payload.get("decision") or ev.payload.get("overall_decision") or ""
            decision_upper = f"{ev_type} {str(decision)}".upper()
            if "BLOCK" in decision_upper:
                blocked_count += 1
            elif "WARN" in decision_upper:
                gate_warn_count += 1
            else:
                ready_count += 1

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
                status_str = (r.last_gate_status or "READY").upper()
                if "BLOCK" in status_str:
                    blocked_count += 1
                elif "WARN" in status_str:
                    gate_warn_count += 1
                else:
                    ready_count += 1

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
        fs_has_trusted = latest_snap is not None and bool(latest_snap.is_trusted)
        fs_freshness = None
        if latest_snap and latest_snap.retrieved_at:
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
            last_activity_at=latest_snap.retrieved_at if latest_snap else (fs_rec.last_connection_test_at if fs_rec else None),
            freshness_seconds=fs_freshness,
            has_trusted_evidence=fs_has_trusted,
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
        elif not fs_has_trusted or (fs_freshness and fs_freshness > 86400):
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

            # Guard assessment details
            assessment = r.last_guard_assessment or {}
            rule_results = assessment.get("rule_results", [])
            breached_rule = next((rr for rr in rule_results if rr.get("breached")), None)
            if not breached_rule and rule_results:
                breached_rule = rule_results[0]

            main_metric = breached_rule.get("metric_name") if breached_rule else "http_error_rate"
            obs_val = breached_rule.get("observed_value") if breached_rule else None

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

            evidence_quality = assessment.get("evidence_quality") or "MEDIUM"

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

            # Metric comparison details
            metric_details = None
            ctrl_val = assessment.get("control_value")
            trt_val = assessment.get("treatment_value")
            has_comparison = ctrl_val is not None and trt_val is not None

            metric_details = AttentionQueueMetricDetails(
                metric_name=main_metric,
                observed_value=obs_val,
                observed_value_formatted=obs_val_fmt,
                control_value=ctrl_val,
                treatment_value=trt_val,
                has_valid_comparison=has_comparison,
                absolute_difference=assessment.get("absolute_difference"),
                relative_difference=assessment.get("relative_difference"),
                sample_count_control=assessment.get("sample_count_control"),
                sample_count_treatment=assessment.get("sample_count_treatment"),
                window_start=assessment.get("window_start"),
                window_end=assessment.get("window_end"),
                configured_threshold=breached_rule.get("threshold") if breached_rule else None,
                evidence_freshness_seconds=assessment.get("evidence_freshness_seconds"),
                evidence_quality=evidence_quality,
                guard_recommendation=r.last_guard_recommendation or assessment.get("recommendation") or "HOLD",
            )

            serialized_invs = [_serialize_investigation(inv, db) for inv in invs]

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
                    action_url=f"/app/rollouts/{inv.rollout_id}?tab=investigation",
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
                        action_url=f"/app/rollouts/{inv.rollout_id}?tab=investigation",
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
