"""Pydantic response schemas for Chronicle audit endpoints."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.utils.datetimes import UtcDateTime


class ChronicleEventResponse(BaseModel):
    """Full tamper-evident Chronicle event envelope."""

    model_config = ConfigDict(from_attributes=True)

    event_id: str
    stream_key: str
    stream_sequence: int
    event_type: str
    schema_version: str
    event_timestamp: UtcDateTime
    recorded_timestamp: UtcDateTime
    environment: str
    feature_name: str
    experiment_id: Optional[str] = None
    rollout_id: Optional[str] = None
    incident_id: Optional[str] = None
    correlation_id: str
    source_component: str
    evidence_kind: str
    payload: Dict[str, Any] = Field(default_factory=dict)
    payload_hash: str
    previous_event_hash: Optional[str] = None
    event_hash: str


class ChronicleStreamSummary(BaseModel):
    """Metadata for one append-only Chronicle stream."""

    stream_key: str
    event_count: int
    first_event_timestamp: Optional[UtcDateTime] = None
    last_event_timestamp: Optional[UtcDateTime] = None
    head_sequence: int
    head_event_hash: Optional[str] = None


class StreamIntegrityResponse(BaseModel):
    """Integrity verification result for a single stream."""

    stream_key: str
    is_valid: bool
    event_count: int
    checked_at: UtcDateTime
    errors: List[str] = Field(default_factory=list)


class ChronicleIntegrityResponse(BaseModel):
    """Aggregate integrity verification result across one or more streams."""

    is_valid: bool
    checked_at: UtcDateTime
    event_count: int
    streams_checked: List[StreamIntegrityResponse] = Field(default_factory=list)
    streams_skipped: List[str] = Field(default_factory=list)
    errors: List[str] = Field(default_factory=list)


class ChronicleSummaryResponse(BaseModel):
    """Aggregate Chronicle counts for dashboards and pagination hints."""

    total_events: int
    stream_count: int
    evidence_kind_counts: Dict[str, int] = Field(default_factory=dict)
    event_type_counts: Dict[str, int] = Field(default_factory=dict)
    first_event_timestamp: Optional[UtcDateTime] = None
    last_event_timestamp: Optional[UtcDateTime] = None
