"""Pydantic request and response schemas for Flagsmith API routes."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.utils.datetimes import UtcDateTime


class FlagsmithConnectRequest(BaseModel):
    """Administrator request to configure Flagsmith connection credentials."""

    model_config = ConfigDict(extra="forbid")

    api_url: str = Field(
        default="https://api.flagsmith.com/api/v1",
        description="Flagsmith Management API base URL (SaaS or self-hosted)",
        min_length=1,
        max_length=512,
    )
    master_api_key: str = Field(
        ...,
        description="Flagsmith Organization Master API Key",
        min_length=8,
        max_length=256,
    )


class FlagsmithIntegrationStatusResponse(BaseModel):
    """Safe integration status view for administrators (never returns raw secrets)."""

    model_config = ConfigDict(from_attributes=True)

    is_configured: bool
    status: str
    api_url: Optional[str] = None
    master_api_key_last_four: Optional[str] = None
    selected_project_id: Optional[int] = None
    selected_project_name: Optional[str] = None
    selected_environment_id: Optional[int] = None
    selected_environment_name: Optional[str] = None
    last_connection_test_at: Optional[UtcDateTime] = None
    last_connection_test_success: Optional[bool] = None
    last_connection_test_error: Optional[str] = None
    last_successful_connection_at: Optional[UtcDateTime] = None
    last_snapshot_retrieval_at: Optional[UtcDateTime] = None
    has_trusted_snapshot: bool = False
    has_live_snapshot: bool = False
    latest_snapshot_provenance: Optional[str] = None
    latest_snapshot_fingerprint: Optional[str] = None
    latest_snapshot_completeness: Optional[str] = None
    snapshot_freshness_seconds: Optional[float] = None
    is_snapshot_stale: bool = False


class FlagsmithConnectionTestResponse(BaseModel):
    """Structured report returned from a connection test."""

    success: bool
    stage: str
    error_type: Optional[str] = None
    error_message: Optional[str] = None
    tested_at: UtcDateTime
    details: Dict[str, Any] = Field(default_factory=dict)


class ProjectSummaryResponse(BaseModel):
    """Safe summary of an accessible Flagsmith project."""

    id: int
    name: str
    organisation: Optional[int] = None
    hide_disabled_flags: bool = False


class EnvironmentSummaryResponse(BaseModel):
    """Safe summary of a Flagsmith environment belonging to a project."""

    id: int
    name: str
    project_id: int
    use_v2_feature_versioning: bool = False
    allow_client_traits: bool = True
    api_key_masked: Optional[str] = None


class FlagsmithSelectionRequest(BaseModel):
    """Administrator request to select target project and environment."""

    model_config = ConfigDict(extra="forbid")

    project_id: int = Field(..., description="Flagsmith Project ID", ge=1)
    environment_id: int = Field(..., description="Flagsmith Environment ID", ge=1)


class FlagsmithSnapshotSummaryResponse(BaseModel):
    """Metadata summary of a retrieved or persisted configuration snapshot."""

    model_config = ConfigDict(from_attributes=True)

    snapshot_id: str
    project_id: int
    project_name: str
    environment_id: int
    environment_name: str
    fingerprint: str
    completeness: str
    is_trusted: bool
    is_complete: bool = True
    provenance: str = "SYNTHETIC_FIXTURE"
    is_live_provenance: bool = False
    integration_id: Optional[int] = None
    features_count: int
    feature_states_count: int
    segments_count: int
    feature_segments_count: int
    issues: List[str] = Field(default_factory=list)
    feature_names: List[str] = Field(default_factory=list)
    retrieved_at: UtcDateTime
    created_at: UtcDateTime


class FlagsmithDisconnectRequest(BaseModel):
    """Confirmation request to disconnect Flagsmith integration."""

    model_config = ConfigDict(extra="forbid")

    confirm: bool = Field(
        ...,
        description="Explicit confirmation to disconnect Flagsmith credentials",
    )


class FlagsmithDisconnectResponse(BaseModel):
    """Response confirming disconnection and historical evidence retention."""

    success: bool = True
    message: str
    historical_evidence_retained: bool = True

