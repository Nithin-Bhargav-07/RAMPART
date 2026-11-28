"""Pydantic schemas for operational rollouts API."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field

from app.utils.datetimes import UtcDateTime


class CreateRolloutRequest(BaseModel):
    """Payload to create an operational rollout from a trusted snapshot."""

    model_config = ConfigDict(extra="forbid")

    snapshot_id: str = Field(..., min_length=1, max_length=64)
    feature_name: str = Field(..., min_length=1, max_length=128)
    canary_percentage: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    guard_policy: Optional[Dict[str, Any]] = None
    required_metrics: Optional[List[str]] = None
    minimum_traffic_per_window: Optional[int] = Field(default=100, ge=1)


class RolloutResponse(BaseModel):
    """Detailed response representation of a rollout."""

    model_config = ConfigDict(from_attributes=True)

    rollout_id: str
    feature_name: str
    environment: str
    experiment_id: str
    snapshot_id: Optional[str] = None
    status: str
    is_experiment: bool
    rollout_type: str
    control_variant: str
    treatment_variants: List[str]
    variant_allocations: List[Dict[str, Any]]
    required_metrics: List[str]
    minimum_traffic_per_window: int
    config_version: str
    config_fingerprint: str
    last_gate_status: Optional[str] = None
    last_guard_status: Optional[str] = None
    last_guard_recommendation: Optional[str] = None
    project_name: Optional[str] = None
    evidence_quality: Optional[str] = None
    last_evaluated_at: Optional[UtcDateTime] = None
    consecutive_breaches: int = 0
    snapshot_provenance: Optional[str] = None
    provenance_classification: str = "UNVERIFIED"
    is_live_provenance: bool = False
    is_synthetic: bool = False
    is_historical_test: bool = False
    gate_evidence_kind: str = "MISSING"
    guard_evidence_kind: str = "MISSING"
    operating_mode: str = "OPERATIONAL"
    created_at: UtcDateTime
    updated_at: UtcDateTime


class GateEvaluateRequest(BaseModel):
    """Options for Gate pre-rollout validation."""

    model_config = ConfigDict(extra="forbid")

    strict_readiness: bool = Field(default=False)


class GuardEvaluateRequest(BaseModel):
    """Options for manual Guard operational evaluation."""

    model_config = ConfigDict(extra="forbid")

    window_minutes: int = Field(default=5, ge=1, le=1440)
    window_start: Optional[UtcDateTime] = None
    window_end: Optional[UtcDateTime] = None


class ChronicleTimelineEventResponse(BaseModel):
    """Chronicle event entry in rollout timeline."""

    event_id: str
    event_type: str
    event_timestamp: UtcDateTime
    source_component: str
    evidence_kind: str
    payload: Dict[str, Any]
    event_hash: str

