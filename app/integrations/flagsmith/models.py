"""RAMPART-owned models representing normalised Flagsmith configuration resources.

Guarantees:
- Pure RAMPART-owned typed models; framework-agnostic.
- Environment SDK keys and credentials are not exposed in snapshots.
- Immutable and frozen configurations where appropriate.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class FlagsmithSnapshotCompleteness(str, Enum):
    """Completeness indicator for a retrieved Flagsmith configuration snapshot."""

    COMPLETE = "COMPLETE"
    PARTIAL = "PARTIAL"
    UNSUPPORTED = "UNSUPPORTED"


class FlagsmithProject(BaseModel):
    """Normalised Flagsmith Project."""

    model_config = ConfigDict(frozen=True)

    id: int
    name: str
    uuid: Optional[str] = None
    organisation: Optional[int] = None
    hide_disabled_flags: bool = False


class FlagsmithEnvironment(BaseModel):
    """Normalised Flagsmith Environment."""

    model_config = ConfigDict(frozen=True)

    id: int
    name: str
    project: int
    use_v2_feature_versioning: bool = False
    allow_client_traits: bool = True


class FlagsmithMultivariateOption(BaseModel):
    """Global multivariate option definition belonging to a feature."""

    model_config = ConfigDict(frozen=True)

    id: int
    feature: int
    type: str
    value: Any
    key: Optional[str] = None
    default_percentage_allocation: float = 0.0


class FlagsmithFeature(BaseModel):
    """Normalised Flagsmith Feature."""

    model_config = ConfigDict(frozen=True)

    id: int
    name: str
    type: str = "FLAG"  # FLAG or MULTIVARIATE
    default_enabled: bool = False
    initial_value: Any = None
    description: Optional[str] = None
    project: int
    multivariate_options: List[FlagsmithMultivariateOption] = Field(default_factory=list)


class FlagsmithMultivariateAllocation(BaseModel):
    """Environment-specific multivariate allocation joining a feature state to an option."""

    model_config = ConfigDict(frozen=True)

    multivariate_feature_option_id: int
    percentage_allocation: float
    option_value: Any = None
    option_key: Optional[str] = None


class FlagsmithSegmentCondition(BaseModel):
    """Individual rule condition within a Flagsmith segment."""

    model_config = ConfigDict(frozen=True)

    operator: str
    property: str
    value: Any


class FlagsmithSegmentRule(BaseModel):
    """Segment rule group (ALL, ANY, NONE)."""

    model_config = ConfigDict(frozen=True)

    type: str  # ALL, ANY, NONE
    rules: List[FlagsmithSegmentRule] = Field(default_factory=list)
    conditions: List[FlagsmithSegmentCondition] = Field(default_factory=list)


class FlagsmithSegment(BaseModel):
    """Normalised Flagsmith Segment definition."""

    model_config = ConfigDict(frozen=True)

    id: int
    name: str
    description: Optional[str] = None
    project: int
    rules: List[FlagsmithSegmentRule] = Field(default_factory=list)
    feature: Optional[int] = None


class FlagsmithFeatureSegment(BaseModel):
    """Mapping of a feature override to a segment within an environment."""

    model_config = ConfigDict(frozen=True)

    id: int
    feature: int
    segment: int
    environment: int
    priority: int
    segment_name: Optional[str] = None


class FlagsmithFeatureState(BaseModel):
    """Environment-specific state for a feature.

    Represents standard non-identity states (base flag state or segment overrides).
    """

    model_config = ConfigDict(frozen=True)

    id: int
    feature_id: int
    feature_name: str
    enabled: bool
    value: Any = None
    environment_id: int
    version: Optional[int] = None
    version_uuid: Optional[str] = None
    live_from: Optional[datetime] = None
    feature_segment_id: Optional[int] = None
    multivariate_allocations: List[FlagsmithMultivariateAllocation] = Field(
        default_factory=list
    )


class SnapshotProvenance(str, Enum):
    """Origin and authenticity classification of a configuration snapshot."""

    FLAGSMITH_LIVE = "FLAGSMITH_LIVE"
    SYNTHETIC_FIXTURE = "SYNTHETIC_FIXTURE"
    LOCAL_IMPORT = "LOCAL_IMPORT"


class FlagsmithConfigurationSnapshot(BaseModel):
    """Comprehensive, deterministic snapshot of Flagsmith configuration for an environment.

    Includes canonical SHA-256 fingerprint of evaluation and targeting rules.
    """

    model_config = ConfigDict(frozen=True)

    project_id: int
    project_name: str
    environment_id: int
    environment_name: str
    features: List[FlagsmithFeature] = Field(default_factory=list)
    feature_states: List[FlagsmithFeatureState] = Field(default_factory=list)
    segments: List[FlagsmithSegment] = Field(default_factory=list)
    feature_segments: List[FlagsmithFeatureSegment] = Field(default_factory=list)
    source_origin: str
    retrieved_at: datetime
    adapter_version: str = "1.0.0"
    completeness: FlagsmithSnapshotCompleteness = FlagsmithSnapshotCompleteness.COMPLETE
    issues: List[str] = Field(default_factory=list)
    fingerprint: str = ""
    provenance: SnapshotProvenance = SnapshotProvenance.SYNTHETIC_FIXTURE
    integration_id: Optional[int] = None

    @property
    def is_complete(self) -> bool:
        """Indicates whether the snapshot is complete and issue-free for structural evaluation.

        Structural completeness is independent of origin: a synthetic fixture may be
        complete, but only live capture yields genuine production evidence.
        """
        return (
            self.completeness == FlagsmithSnapshotCompleteness.COMPLETE
            and len(self.issues) == 0
            and bool(self.fingerprint)
            and len(self.features) > 0
            and len(self.feature_states) > 0
        )

    @property
    def is_live_provenance(self) -> bool:
        """Indicates whether this snapshot has verified live Flagsmith provenance."""
        return self.provenance == SnapshotProvenance.FLAGSMITH_LIVE

    @property
    def is_trusted(self) -> bool:
        """Indicates structural completeness (deprecated alias for is_complete)."""
        return self.is_complete


class ConnectionTestResult(BaseModel):
    """Structured result of a Flagsmith Management API connection test."""

    model_config = ConfigDict(frozen=True)

    success: bool
    stage: str  # CONNECTIVITY, AUTHENTICATION, PROJECT_ACCESS, ENVIRONMENT_ACCESS, COMPLETE
    error_type: Optional[str] = None
    message: str
    details: dict[str, Any] = Field(default_factory=dict)

