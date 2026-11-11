"""Domain models, enumerations, and snapshot containers for RAMPART Chronicle.

Preserves immutable rollout events, Gate assessments, Guard decisions,
metric observations, operator decisions, and incident lifecycles.
"""

from __future__ import annotations

import enum
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator

from rampart.gate.models import (
    ConfigValidationResult,
    GateAssessment,
    MonitoringReadinessResult,
    ScenarioResult,
)
from rampart.guard.models import (
    EvidenceQuality,
    GuardAssessment,
    NormalizedObservation,
    Recommendation,
    TriggeredRule,
)
from rampart.guard.policy import GuardPolicy


# ── Enumerations ─────────────────────────────────────────────────────────────

class EventType(str, enum.Enum):
    """Chronicle event types across all RAMPART lifecycles."""

    # Rollout lifecycle events
    ROLLOUT_CREATED = "ROLLOUT_CREATED"
    ROLLOUT_CONFIG_VALIDATED = "ROLLOUT_CONFIG_VALIDATED"
    ROLLOUT_STARTED = "ROLLOUT_STARTED"
    ROLLOUT_ALLOCATION_CHANGED = "ROLLOUT_ALLOCATION_CHANGED"
    ROLLOUT_PAUSED = "ROLLOUT_PAUSED"
    ROLLOUT_COMPLETED = "ROLLOUT_COMPLETED"

    # Gate pre-rollout validation events
    GATE_ASSESSMENT_CREATED = "GATE_ASSESSMENT_CREATED"
    GATE_ASSESSMENT_READY = "GATE_ASSESSMENT_READY"
    GATE_ASSESSMENT_WARNING = "GATE_ASSESSMENT_WARNING"
    GATE_ASSESSMENT_BLOCKED = "GATE_ASSESSMENT_BLOCKED"

    # Guard risk assessment events
    GUARD_ASSESSMENT_CREATED = "GUARD_ASSESSMENT_CREATED"
    GUARD_RISK_STATUS_CHANGED = "GUARD_RISK_STATUS_CHANGED"
    GUARD_RECOMMENDATION_GENERATED = "GUARD_RECOMMENDATION_GENERATED"
    GUARD_EVIDENCE_INSUFFICIENT = "GUARD_EVIDENCE_INSUFFICIENT"
    GUARD_MONITORING_UNAVAILABLE = "GUARD_MONITORING_UNAVAILABLE"

    # Metric observation events
    METRIC_OBSERVATION_RECORDED = "METRIC_OBSERVATION_RECORDED"

    # Operator and protection events (recorded only; Chronicle never executes actions)
    OPERATOR_REVIEWED_ASSESSMENT = "OPERATOR_REVIEWED_ASSESSMENT"
    OPERATOR_APPROVED_ACTION = "OPERATOR_APPROVED_ACTION"
    OPERATOR_REJECTED_RECOMMENDATION = "OPERATOR_REJECTED_RECOMMENDATION"
    ROLLOUT_PAUSE_REQUESTED = "ROLLOUT_PAUSE_REQUESTED"
    ROLLBACK_REQUESTED = "ROLLBACK_REQUESTED"
    PROTECTION_ACTION_SUCCEEDED = "PROTECTION_ACTION_SUCCEEDED"
    PROTECTION_ACTION_FAILED = "PROTECTION_ACTION_FAILED"

    # Incident & investigation management events
    INCIDENT_OPENED = "INCIDENT_OPENED"
    INCIDENT_UPDATED = "INCIDENT_UPDATED"
    INCIDENT_RESOLVED = "INCIDENT_RESOLVED"
    RECOVERY_VERIFIED = "RECOVERY_VERIFIED"
    INVESTIGATION_CREATED = "INVESTIGATION_CREATED"
    INVESTIGATION_ACKNOWLEDGED = "INVESTIGATION_ACKNOWLEDGED"
    INVESTIGATION_ASSIGNED = "INVESTIGATION_ASSIGNED"
    INVESTIGATION_STATUS_CHANGED = "INVESTIGATION_STATUS_CHANGED"
    INVESTIGATION_NOTE_ADDED = "INVESTIGATION_NOTE_ADDED"
    INVESTIGATION_RESOLVED = "INVESTIGATION_RESOLVED"
    INVESTIGATION_DISMISSED = "INVESTIGATION_DISMISSED"

    # Rollout lifecycle transitions
    ROLLOUT_LIFECYCLE_TRANSITION = "ROLLOUT_LIFECYCLE_TRANSITION"


class EvidenceKind(str, enum.Enum):
    """Provenance and classification of evidence backing a Chronicle event."""

    PRODUCTION = "PRODUCTION"
    SIMULATED = "SIMULATED"
    OPERATOR_RECORDED = "OPERATOR_RECORDED"
    SYSTEM_GENERATED = "SYSTEM_GENERATED"


# ── Evidence Snapshot Containers ─────────────────────────────────────────────

class GuardEvidenceSnapshot(BaseModel):
    """Immutable evidence snapshot preserved at Guard evaluation time.

    Captures the exact observation, policy snapshot, triggered rules, and
    assessment result so decisions are permanently traceable.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    assessment: GuardAssessment
    observation: NormalizedObservation
    guard_policy: GuardPolicy
    policy_version: str
    observation_window_start: datetime
    observation_window_end: datetime
    evidence_quality: EvidenceQuality
    triggered_rules: list[TriggeredRule] = Field(default_factory=list)
    recommendation: Recommendation

    @field_validator("observation_window_start", "observation_window_end")
    @classmethod
    def validate_tz_aware(cls, dt: datetime) -> datetime:
        if dt.tzinfo is None:
            raise ValueError("Timestamps in GuardEvidenceSnapshot must be timezone-aware.")
        return dt


class GateEvidenceSnapshot(BaseModel):
    """Immutable evidence snapshot preserved at Gate pre-rollout validation time.

    Gate scenario results are explicitly classified as simulated evidence.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    assessment: GateAssessment
    config_fingerprint: str
    config_validation: ConfigValidationResult
    monitoring_readiness: MonitoringReadinessResult
    scenario_results: list[ScenarioResult] = Field(default_factory=list)
    is_simulated_evidence: bool = Field(default=True)


class MetricObservationSnapshot(BaseModel):
    """Normalized aggregate metric observation snapshot stored for auditability."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    feature_name: str
    experiment_id: str
    control_variant: str
    treatment_variant: str
    window_start: datetime
    window_end: datetime
    control_sample_count: int
    treatment_sample_count: int
    control_error_count: int | None = None
    treatment_error_count: int | None = None
    control_error_rate: float | None = None
    treatment_error_rate: float | None = None
    control_p95_latency_ms: float | None = None
    treatment_p95_latency_ms: float | None = None
    data_freshness_seconds: float | None = None
    source: str = "normalized"

    @field_validator("window_start", "window_end")
    @classmethod
    def validate_tz_aware(cls, dt: datetime) -> datetime:
        if dt.tzinfo is None:
            raise ValueError("Timestamps in MetricObservationSnapshot must be timezone-aware.")
        return dt


# ── Canonical Chronicle Event Envelope ───────────────────────────────────────

class ChronicleEvent(BaseModel):
    """Immutable, tamper-evident event envelope representing a Chronicle record."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    event_id: str = Field(default_factory=lambda: str(uuid4()))
    stream_key: str = Field(..., min_length=1, max_length=256)
    stream_sequence: int = Field(default=1, ge=1)

    event_type: EventType
    schema_version: str = Field(default="1.0.0", min_length=1, max_length=16)

    event_timestamp: datetime
    recorded_timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    environment: str = Field(..., min_length=1, max_length=64)
    feature_name: str = Field(..., min_length=1, max_length=128)
    experiment_id: str | None = Field(default=None, max_length=128)
    rollout_id: str | None = Field(default=None, max_length=128)
    incident_id: str | None = Field(default=None, max_length=128)
    correlation_id: str = Field(default_factory=lambda: str(uuid4()), max_length=128)

    source_component: str = Field(..., min_length=1, max_length=64)
    evidence_kind: EvidenceKind

    payload: dict[str, Any] = Field(default_factory=dict)
    payload_hash: str = Field(..., min_length=64, max_length=64)
    previous_event_hash: str | None = Field(default=None, min_length=64, max_length=64)
    event_hash: str = Field(..., min_length=64, max_length=64)

    @field_validator("event_timestamp", "recorded_timestamp")
    @classmethod
    def validate_utc(cls, dt: datetime) -> datetime:
        if dt.tzinfo is None:
            raise ValueError("Chronicle event timestamps must be timezone-aware.")
        return dt

