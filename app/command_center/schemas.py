"""Pydantic schemas for the Command Center operational workspace."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field

from app.investigations.schemas import InvestigationResponse
from app.utils.datetimes import UtcDateTime


class MonitoringIntegrationHealth(BaseModel):
    """Detailed health status for a single integration."""

    model_config = ConfigDict(from_attributes=True)

    is_configured: bool
    is_connected: bool
    status: str
    target_info: Optional[str] = None
    last_activity_at: Optional[UtcDateTime] = None
    freshness_seconds: Optional[float] = None
    has_trusted_evidence: bool = False
    latest_snapshot_provenance: Optional[str] = None
    last_error: Optional[str] = None


class CommandCenterSummaryResponse(BaseModel):
    """Operational summary metrics for the Command Center top row."""

    model_config = ConfigDict(from_attributes=True)

    active_rollouts_count: int
    needs_attention_count: int
    needs_attention_breakdown: Dict[str, int] = Field(
        default_factory=lambda: {"CRITICAL": 0, "WARNING": 0, "INFO": 0}
    )
    gate_assessments_24h_count: int
    gate_assessments_breakdown: Dict[str, int] = Field(
        default_factory=lambda: {"READY": 0, "WARNING": 0, "BLOCKED": 0}
    )
    monitoring_status: str  # BOTH_CONNECTED_HEALTHY, ONE_UNAVAILABLE, BOTH_UNAVAILABLE, DEGRADED
    monitoring_label: str
    flagsmith_health: MonitoringIntegrationHealth
    prometheus_health: MonitoringIntegrationHealth
    last_refreshed_at: UtcDateTime
    operating_mode: str = "OPERATIONAL"
    demo_rollouts_count: int = 0
    historical_test_rollouts_count: int = 0
    total_rollouts_count: int = 0
    demo_attention_count: int = 0


class AttentionQueueMetricDetails(BaseModel):
    """Rich evidence metrics for expanded Attention Queue items."""

    metric_name: str
    observed_value: Optional[float] = None
    observed_value_formatted: str = "Unavailable"
    control_value: Optional[float] = None
    treatment_value: Optional[float] = None
    has_valid_comparison: bool = False
    absolute_difference: Optional[float] = None
    relative_difference: Optional[float] = None
    sample_count_control: Optional[int] = None
    sample_count_treatment: Optional[int] = None
    window_start: Optional[UtcDateTime] = None
    window_end: Optional[UtcDateTime] = None
    configured_threshold: Optional[float] = None
    evidence_freshness_seconds: Optional[float] = None
    evidence_quality: str = "INSUFFICIENT"
    guard_recommendation: str = "HOLD"


class AttentionQueueItem(BaseModel):
    """Rollout item in the Attention Queue, grouped by rollout."""

    model_config = ConfigDict(from_attributes=True)

    rollout_id: str
    feature_name: str
    project_name: Optional[str] = None
    environment: str
    lifecycle_status: str
    guard_status: str
    investigation_status: str
    highest_severity: str
    main_metric: str
    observed_value: Optional[float] = None
    observed_value_formatted: str = "Unavailable"
    evidence_quality: str
    duration_sustained_breach: Optional[str] = None
    last_evaluated_at: Optional[UtcDateTime] = None
    assigned_operator: Optional[str] = None
    provenance_classification: str = "UNVERIFIED"
    is_synthetic: bool = False
    is_historical_test: bool = False
    evidence_kind: str = "MISSING"
    investigations: List[InvestigationResponse] = Field(default_factory=list)
    metric_details: Optional[AttentionQueueMetricDetails] = None


class CommandCenterActivityItem(BaseModel):
    """Chronicle operational activity item for the last 24 hours."""

    model_config = ConfigDict(from_attributes=True)

    event_id: str
    event_type: str
    description: str
    feature_name: Optional[str] = None
    rollout_id: Optional[str] = None
    actor_username: Optional[str] = None
    timestamp: UtcDateTime
    evidence_kind: str


class RecommendedActionItem(BaseModel):
    """Operational recommendation derived from actual backend state."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    reason: str
    target: str
    evidence: str
    action_type: str  # NAVIGATE | TRIGGER
    action_url: str
    action_label: str
    severity: str  # CRITICAL | WARNING | INFO
    required_role: str  # DEVELOPER | OPERATOR | ADMIN

