"""High-level service interface for RAMPART Chronicle.

Provides explicit integration methods for:
- Recording Gate pre-rollout validation assessments (marked as SIMULATED evidence).
- Recording Guard risk assessments (capturing exact observation, policy, and rules).
- Recording aggregate metric observations (PRODUCTION evidence).
- Recording operator actions and reviews (OPERATOR_RECORDED).
- Recording rollout and incident lifecycle events.
- Querying timeline histories and auditing cryptographic chain integrity.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Sequence
from uuid import uuid4

from rampart.chronicle.exceptions import ChronicleValidationError
from rampart.chronicle.models import (
    ChronicleEvent,
    EventType,
    EvidenceKind,
    GateEvidenceSnapshot,
    GuardEvidenceSnapshot,
    MetricObservationSnapshot,
)
from rampart.chronicle.repository import ChronicleRepository
from rampart.chronicle.verifier import IntegrityVerifier, StreamIntegrityResult
from rampart.gate.models import GateAssessment, GateStatus
from rampart.guard.models import (
    EvidenceQuality,
    GuardAssessment,
    NormalizedObservation,
)
from rampart.guard.policy import GuardPolicy


class ChronicleService:
    """Service facade coordinating Chronicle recording, queries, and chain verification."""

    def __init__(self, repository: ChronicleRepository) -> None:
        """Initialize ChronicleService with an underlying repository."""
        self._repository = repository
        self._verifier = IntegrityVerifier(repository=repository)

    # ── Explicit Recording APIs ──────────────────────────────────────────────

    def record_guard_assessment(
        self,
        assessment: GuardAssessment,
        observation: NormalizedObservation,
        guard_policy: GuardPolicy,
        environment: str = "production",
        stream_key: str | None = None,
        rollout_id: str | None = None,
        incident_id: str | None = None,
        correlation_id: str | None = None,
        event_timestamp: datetime | None = None,
        evidence_kind: EvidenceKind = EvidenceKind.PRODUCTION,
    ) -> ChronicleEvent:
        """Preserve an immutable Guard assessment and its evaluation evidence.

        Parameters
        ----------
        assessment:
            The GuardAssessment produced by GuardEngine.
        observation:
            The exact NormalizedObservation evaluated.
        guard_policy:
            The exact GuardPolicy configuration used for evaluation.
        environment:
            Target deployment environment.
        stream_key:
            Optional stream key; defaults to '{environment}:{feature_name}'.
        rollout_id:
            Optional rollout identifier.
        incident_id:
            Optional incident identifier.
        correlation_id:
            Optional correlation identifier.
        event_timestamp:
            Optional event occurrence timestamp; defaults to assessment.evaluated_at.

        Returns
        -------
        ChronicleEvent
        """
        snapshot = GuardEvidenceSnapshot(
            assessment=assessment,
            observation=observation,
            guard_policy=guard_policy,
            policy_version=guard_policy.policy_version,
            observation_window_start=observation.window_start,
            observation_window_end=observation.window_end,
            evidence_quality=assessment.evidence_quality,
            triggered_rules=assessment.triggered_rules,
            recommendation=assessment.recommendation,
        )

        if assessment.evidence_quality == EvidenceQuality.INSUFFICIENT:
            event_type = EventType.GUARD_EVIDENCE_INSUFFICIENT
        else:
            event_type = EventType.GUARD_ASSESSMENT_CREATED

        ev_time = event_timestamp or assessment.evaluated_at
        corr_id = correlation_id or str(uuid4())

        return self._repository.append_event(
            event_type=event_type,
            environment=environment,
            feature_name=assessment.feature_name,
            experiment_id=assessment.experiment_id,
            rollout_id=rollout_id,
            incident_id=incident_id,
            correlation_id=corr_id,
            source_component="guard",
            evidence_kind=evidence_kind,
            payload=snapshot.model_dump(mode="json"),
            stream_key=stream_key,
            event_timestamp=ev_time,
        )

    def record_gate_assessment(
        self,
        assessment: GateAssessment,
        environment: str | None = None,
        stream_key: str | None = None,
        rollout_id: str | None = None,
        correlation_id: str | None = None,
        event_timestamp: datetime | None = None,
    ) -> ChronicleEvent:
        """Preserve an immutable Gate pre-rollout validation assessment.

        Scenario outcomes are explicitly marked as SIMULATED evidence.
        """
        env = environment or assessment.environment
        snapshot = GateEvidenceSnapshot(
            assessment=assessment,
            config_fingerprint=assessment.config_fingerprint,
            config_validation=assessment.config_validation,
            monitoring_readiness=assessment.monitoring_readiness,
            scenario_results=assessment.scenario_results,
            is_simulated_evidence=True,
        )

        if assessment.status == GateStatus.READY:
            event_type = EventType.GATE_ASSESSMENT_READY
        elif assessment.status == GateStatus.WARNING:
            event_type = EventType.GATE_ASSESSMENT_WARNING
        elif assessment.status == GateStatus.BLOCKED:
            event_type = EventType.GATE_ASSESSMENT_BLOCKED
        else:
            event_type = EventType.GATE_ASSESSMENT_CREATED

        ev_time = event_timestamp or assessment.evaluated_at
        corr_id = correlation_id or str(uuid4())

        return self._repository.append_event(
            event_type=event_type,
            environment=env,
            feature_name=assessment.feature_name,
            experiment_id=assessment.experiment_id,
            rollout_id=rollout_id,
            correlation_id=corr_id,
            source_component="gate",
            evidence_kind=EvidenceKind.SIMULATED,
            payload=snapshot.model_dump(mode="json"),
            stream_key=stream_key,
            event_timestamp=ev_time,
        )

    def record_metric_observation(
        self,
        observation: NormalizedObservation,
        environment: str = "production",
        stream_key: str | None = None,
        rollout_id: str | None = None,
        correlation_id: str | None = None,
        event_timestamp: datetime | None = None,
    ) -> ChronicleEvent:
        """Preserve a normalized aggregate metric observation."""
        snapshot = MetricObservationSnapshot(
            feature_name=observation.feature_name,
            experiment_id=observation.experiment_id,
            control_variant=observation.control_variant,
            treatment_variant=observation.treatment_variant,
            window_start=observation.window_start,
            window_end=observation.window_end,
            control_sample_count=observation.control_sample_count,
            treatment_sample_count=observation.treatment_sample_count,
            control_error_count=observation.control_error_count,
            treatment_error_count=observation.treatment_error_count,
            control_error_rate=observation.control_error_rate,
            treatment_error_rate=observation.treatment_error_rate,
            control_p95_latency_ms=observation.control_p95_latency_ms,
            treatment_p95_latency_ms=observation.treatment_p95_latency_ms,
            data_freshness_seconds=observation.data_freshness_seconds,
            source=observation.source,
        )

        ev_time = event_timestamp or observation.evaluated_at
        corr_id = correlation_id or str(uuid4())

        return self._repository.append_event(
            event_type=EventType.METRIC_OBSERVATION_RECORDED,
            environment=environment,
            feature_name=observation.feature_name,
            experiment_id=observation.experiment_id,
            rollout_id=rollout_id,
            correlation_id=corr_id,
            source_component="telemetry",
            evidence_kind=EvidenceKind.PRODUCTION,
            payload=snapshot.model_dump(mode="json"),
            stream_key=stream_key,
            event_timestamp=ev_time,
        )

    def record_operator_action(
        self,
        action_type: EventType,
        environment: str,
        feature_name: str,
        operator_role: str,
        reason: str,
        experiment_id: str | None = None,
        rollout_id: str | None = None,
        incident_id: str | None = None,
        correlation_id: str | None = None,
        metadata: dict[str, Any] | None = None,
        event_timestamp: datetime | None = None,
    ) -> ChronicleEvent:
        """Record an operator review or decision (does not execute actions)."""
        valid_operator_types = {
            EventType.OPERATOR_REVIEWED_ASSESSMENT,
            EventType.OPERATOR_APPROVED_ACTION,
            EventType.OPERATOR_REJECTED_RECOMMENDATION,
            EventType.ROLLOUT_PAUSE_REQUESTED,
            EventType.ROLLBACK_REQUESTED,
            EventType.PROTECTION_ACTION_SUCCEEDED,
            EventType.PROTECTION_ACTION_FAILED,
        }
        if action_type not in valid_operator_types:
            raise ChronicleValidationError(
                f"Action type '{action_type.value}' is not a valid operator event type."
            )

        payload = {
            "operator_role": operator_role,
            "action": action_type.value,
            "reason": reason,
            "metadata": metadata or {},
        }

        corr_id = correlation_id or str(uuid4())
        return self._repository.append_event(
            event_type=action_type,
            environment=environment,
            feature_name=feature_name,
            experiment_id=experiment_id,
            rollout_id=rollout_id,
            incident_id=incident_id,
            correlation_id=corr_id,
            source_component="operator",
            evidence_kind=EvidenceKind.OPERATOR_RECORDED,
            payload=payload,
            event_timestamp=event_timestamp,
        )

    def record_rollout_event(
        self,
        event_type: EventType,
        environment: str,
        feature_name: str,
        experiment_id: str,
        rollout_id: str,
        payload: dict[str, Any],
        correlation_id: str | None = None,
        event_timestamp: datetime | None = None,
    ) -> ChronicleEvent:
        """Record a rollout lifecycle progression event."""
        valid_rollout_types = {
            EventType.ROLLOUT_CREATED,
            EventType.ROLLOUT_CONFIG_VALIDATED,
            EventType.ROLLOUT_STARTED,
            EventType.ROLLOUT_ALLOCATION_CHANGED,
            EventType.ROLLOUT_PAUSED,
            EventType.ROLLOUT_COMPLETED,
        }
        if event_type not in valid_rollout_types:
            raise ChronicleValidationError(
                f"Event type '{event_type.value}' is not a valid rollout lifecycle event."
            )

        corr_id = correlation_id or str(uuid4())
        return self._repository.append_event(
            event_type=event_type,
            environment=environment,
            feature_name=feature_name,
            experiment_id=experiment_id,
            rollout_id=rollout_id,
            correlation_id=corr_id,
            source_component="rollout",
            evidence_kind=EvidenceKind.SYSTEM_GENERATED,
            payload=payload,
            event_timestamp=event_timestamp,
        )

    def record_incident_event(
        self,
        incident_id: str,
        event_type: EventType,
        environment: str,
        feature_name: str,
        experiment_id: str | None = None,
        rollout_id: str | None = None,
        payload: dict[str, Any] | None = None,
        correlation_id: str | None = None,
        event_timestamp: datetime | None = None,
    ) -> ChronicleEvent:
        """Record an incident management lifecycle event."""
        valid_incident_types = {
            EventType.INCIDENT_OPENED,
            EventType.INCIDENT_UPDATED,
            EventType.INCIDENT_RESOLVED,
            EventType.RECOVERY_VERIFIED,
        }
        if event_type not in valid_incident_types:
            raise ChronicleValidationError(
                f"Event type '{event_type.value}' is not a valid incident event type."
            )

        corr_id = correlation_id or str(uuid4())
        return self._repository.append_event(
            event_type=event_type,
            environment=environment,
            feature_name=feature_name,
            experiment_id=experiment_id,
            rollout_id=rollout_id,
            incident_id=incident_id,
            correlation_id=corr_id,
            source_component="incident_manager",
            evidence_kind=EvidenceKind.SYSTEM_GENERATED,
            payload=payload or {},
            event_timestamp=event_timestamp,
        )

    # ── Query & Timeline APIs ────────────────────────────────────────────────

    def get_event(self, event_id: str) -> ChronicleEvent | None:
        """Retrieve a single event by ID."""
        return self._repository.get_event(event_id)

    def get_feature_timeline(
        self,
        environment: str,
        feature_name: str,
        limit: int = 50,
        offset: int = 0,
        ascending: bool = True,
    ) -> list[ChronicleEvent]:
        """Retrieve chronologically ordered events for a specific feature flag."""
        return self._repository.list_events(
            environment=environment,
            feature_name=feature_name,
            limit=limit,
            offset=offset,
            ascending=ascending,
        )

    def get_experiment_timeline(
        self,
        environment: str,
        experiment_id: str,
        limit: int = 50,
        offset: int = 0,
        ascending: bool = True,
    ) -> list[ChronicleEvent]:
        """Retrieve chronologically ordered events for a specific experiment."""
        return self._repository.list_events(
            environment=environment,
            experiment_id=experiment_id,
            limit=limit,
            offset=offset,
            ascending=ascending,
        )

    def get_incident_timeline(
        self,
        incident_id: str,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ChronicleEvent]:
        """Retrieve complete chronological incident timeline linking all related events."""
        return self._repository.list_events(
            incident_id=incident_id,
            limit=limit,
            offset=offset,
            ascending=True,  # Incidents must read in chronological order
        )

    def get_correlated_events(
        self,
        correlation_id: str,
        limit: int = 50,
    ) -> list[ChronicleEvent]:
        """Retrieve all events sharing a correlation ID."""
        return self._repository.list_events(
            correlation_id=correlation_id,
            limit=limit,
            ascending=True,
        )

    def list_events(
        self,
        environment: str | None = None,
        feature_name: str | None = None,
        experiment_id: str | None = None,
        rollout_id: str | None = None,
        incident_id: str | None = None,
        correlation_id: str | None = None,
        event_types: Sequence[EventType] | None = None,
        evidence_kinds: Sequence[EvidenceKind] | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        limit: int = 50,
        offset: int = 0,
        ascending: bool = True,
    ) -> list[ChronicleEvent]:
        """General multi-criteria event search with pagination."""
        return self._repository.list_events(
            environment=environment,
            feature_name=feature_name,
            experiment_id=experiment_id,
            rollout_id=rollout_id,
            incident_id=incident_id,
            correlation_id=correlation_id,
            event_types=event_types,
            evidence_kinds=evidence_kinds,
            start_time=start_time,
            end_time=end_time,
            limit=limit,
            offset=offset,
            ascending=ascending,
        )

    def verify_stream_integrity(self, stream_key: str) -> StreamIntegrityResult:
        """Audit the cryptographic hash chain and payload integrity for a stream."""
        return self._verifier.verify_stream(stream_key)

