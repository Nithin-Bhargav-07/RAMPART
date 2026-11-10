"""Domain models and value objects for RAMPART Gate: Pre-Rollout Validation Engine.

Defines:
- GateStatus, ReadinessStatus, and ScenarioId enumerations.
- RolloutConfig: proposed rollout configuration with variant allocations and policy.
- ConfigValidationResult & ValidationIssue: results of static configuration checks.
- MetricReadiness & MonitoringReadinessResult: telemetry capability checks.
- ScenarioResult: outcomes of deterministic Guard scenario simulations.
- GateAssessment: structured, explainable pre-rollout validation report.
"""

from __future__ import annotations

import enum
import hashlib
import json
import re
from datetime import datetime
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator, model_validator

from rampart.guard.models import GuardStatus
from rampart.guard.policy import GuardPolicy


# ── Enumerations ─────────────────────────────────────────────────────────────

class GateStatus(str, enum.Enum):
    """Overall pre-rollout gate status."""

    READY = "READY"
    WARNING = "WARNING"
    BLOCKED = "BLOCKED"


class ReadinessStatus(str, enum.Enum):
    """Status of telemetry readiness for a metric or monitoring overall."""

    AVAILABLE = "AVAILABLE"
    MISSING = "MISSING"
    STALE = "STALE"
    UNVERIFIED = "UNVERIFIED"


class ScenarioId(str, enum.Enum):
    """Identifier for predefined pre-rollout validation failure scenarios."""

    NORMAL_ROLLOUT = "NORMAL_ROLLOUT"
    ERROR_RATE_DEGRADATION = "ERROR_RATE_DEGRADATION"
    LATENCY_DEGRADATION = "LATENCY_DEGRADATION"
    INSUFFICIENT_TRAFFIC = "INSUFFICIENT_TRAFFIC"
    STALE_METRICS = "STALE_METRICS"
    MISSING_MONITORING = "MISSING_MONITORING"


# Regex to detect potential sensitive data (email, tokens, URLs)
_SENSITIVE_PATTERNS = [
    re.compile(r"@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"),  # email address
    re.compile(r"https?://", re.IGNORECASE),          # URLs
    re.compile(r"(sk_live|sk_test|bearer\s+[a-z0-9_-]+)", re.IGNORECASE),  # tokens
]

# Reserved Prometheus metric labels forbidden as variant identifiers
_PROMETHEUS_RESERVED_LABELS = frozenset(
    {"__name__", "job", "instance", "le", "quantile"}
)


# ── Configuration Models ─────────────────────────────────────────────────────

class VariantAllocation(BaseModel):
    """Traffic allocation percentage for a specific flag variant."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    variant: str = Field(..., min_length=1, max_length=64)
    percentage: float = Field(..., ge=0.0, le=100.0)

    @field_validator("variant")
    @classmethod
    def validate_variant_identifier(cls, v: str) -> str:
        for pattern in _SENSITIVE_PATTERNS:
            if pattern.search(v):
                raise ValueError("Variant identifier contains potentially sensitive pattern.")
        if v in _PROMETHEUS_RESERVED_LABELS or v.startswith("__"):
            raise ValueError(
                f"Variant '{v}' is or starts with a reserved Prometheus label name."
            )
        return v.strip()


class RolloutConfig(BaseModel):
    """Proposed feature-flag rollout configuration to be validated by Gate."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    feature_name: str = Field(..., min_length=1, max_length=128)
    environment: str = Field(..., min_length=1, max_length=64)
    experiment_id: str = Field(..., min_length=1, max_length=128)
    control_variant: str = Field(default="control", min_length=1, max_length=64)
    treatment_variants: list[str] = Field(..., min_length=1)
    variant_allocations: list[VariantAllocation] = Field(..., min_length=1)
    guard_policy: GuardPolicy = Field(default_factory=GuardPolicy)
    required_metrics: list[str] = Field(default_factory=lambda: ["error_rate", "latency_p95"])
    minimum_traffic_per_window: int = Field(default=100, ge=1)
    config_version: str = Field(default="1.0.0", min_length=1, max_length=32)

    @field_validator("control_variant")
    @classmethod
    def validate_control_variant(cls, v: str) -> str:
        for pattern in _SENSITIVE_PATTERNS:
            if pattern.search(v):
                raise ValueError("Identifier contains potentially sensitive pattern (email, token, or URL).")
        if v in _PROMETHEUS_RESERVED_LABELS or v.startswith("__"):
            raise ValueError(f"Control variant '{v}' is or starts with a reserved Prometheus label name.")
        return v.strip()

    @field_validator("feature_name", "environment", "experiment_id")
    @classmethod
    def validate_string_no_pii(cls, v: str) -> str:
        for pattern in _SENSITIVE_PATTERNS:
            if pattern.search(v):
                raise ValueError("Identifier contains potentially sensitive pattern (email, token, or URL).")
        return v.strip()

    @field_validator("treatment_variants")
    @classmethod
    def validate_treatment_variants(cls, variants: list[str]) -> list[str]:
        cleaned: list[str] = []
        for v in variants:
            for pattern in _SENSITIVE_PATTERNS:
                if pattern.search(v):
                    raise ValueError("Treatment variant contains potentially sensitive pattern.")
            if v in _PROMETHEUS_RESERVED_LABELS or v.startswith("__"):
                raise ValueError(f"Treatment variant '{v}' is or starts with a reserved Prometheus label name.")
            cleaned.append(v.strip())
        return cleaned

    @model_validator(mode="after")
    def validate_rollout_invariants(self) -> RolloutConfig:
        # Check control is not in treatments
        if self.control_variant in self.treatment_variants:
            raise ValueError(
                f"control_variant '{self.control_variant}' cannot also be in treatment_variants."
            )

        # Check treatments are unique
        if len(self.treatment_variants) != len(set(self.treatment_variants)):
            raise ValueError("treatment_variants list must contain unique variants.")

        # Check total allocation does not exceed 100% (allowing small float tolerance)
        total_pct = sum(va.percentage for va in self.variant_allocations)
        if total_pct > 100.0001:
            raise ValueError(
                f"Total variant allocation ({total_pct:.2f}%) exceeds 100%."
            )

        # Check allocations don't have duplicate variant definitions
        alloc_variants = [va.variant for va in self.variant_allocations]
        if len(alloc_variants) != len(set(alloc_variants)):
            raise ValueError("variant_allocations must not contain duplicate variant entries.")

        return self

    @property
    def config_fingerprint(self) -> str:
        """Deterministic SHA-256 fingerprint representing the configuration state."""
        canonical = {
            "feature_name": self.feature_name,
            "environment": self.environment,
            "experiment_id": self.experiment_id,
            "control_variant": self.control_variant,
            "treatment_variants": sorted(self.treatment_variants),
            "variant_allocations": sorted(
                [(va.variant, round(va.percentage, 4)) for va in self.variant_allocations]
            ),
            "guard_policy_id": self.guard_policy.policy_id,
            "guard_policy_version": self.guard_policy.policy_version,
            "required_metrics": sorted(self.required_metrics),
            "minimum_traffic_per_window": self.minimum_traffic_per_window,
            "config_version": self.config_version,
        }
        raw_bytes = json.dumps(canonical, sort_keys=True).encode("utf-8")
        return hashlib.sha256(raw_bytes).hexdigest()


# ── Validation & Readiness Results ───────────────────────────────────────────

class ValidationIssue(BaseModel):
    """An issue detected during static configuration validation."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    field: str
    issue_type: str = Field(..., pattern="^(ERROR|WARNING)$")
    message: str


class ConfigValidationResult(BaseModel):
    """Result of static configuration validation."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    is_valid: bool
    errors: list[ValidationIssue] = Field(default_factory=list)
    warnings: list[ValidationIssue] = Field(default_factory=list)


class MetricReadiness(BaseModel):
    """Verification readiness details for an individual metric."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    metric_name: str
    status: ReadinessStatus
    distinguishes_variants: bool = True
    details: str = ""


class MonitoringReadinessResult(BaseModel):
    """Result of monitoring capability and freshness verification."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    overall_status: ReadinessStatus
    metrics: list[MetricReadiness] = Field(default_factory=list)
    missing_metrics: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


# ── Scenario Results & Assessment Report ─────────────────────────────────────

class ScenarioResult(BaseModel):
    """Result of running a predefined failure scenario simulation against Guard."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    scenario_id: ScenarioId
    description: str
    simulated_characteristics: dict[str, Any]
    expected_guard_status: GuardStatus
    actual_guard_status: GuardStatus
    passed: bool
    explanation: str


class GateAssessment(BaseModel):
    """Complete, structured pre-rollout validation assessment produced by Gate."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    assessment_id: str = Field(default_factory=lambda: str(uuid4()))
    feature_name: str
    experiment_id: str
    environment: str
    config_fingerprint: str
    evaluated_at: datetime

    status: GateStatus
    config_validation: ConfigValidationResult
    monitoring_readiness: MonitoringReadinessResult
    scenario_results: list[ScenarioResult] = Field(default_factory=list)

    warnings: list[str] = Field(default_factory=list)
    blocking_reasons: list[str] = Field(default_factory=list)
    guard_policy_version: str
    explanation: str

    @computed_field
    @property
    def overall_status(self) -> GateStatus:
        """Alias for status, maintaining compatibility across Guard and Gate conventions."""
        return self.status

    @computed_field
    @property
    def can_proceed(self) -> bool:
        """Whether proposed rollout may proceed based on Gate evaluation."""
        return self.status in (GateStatus.READY, GateStatus.WARNING)

    @field_validator("evaluated_at")
    @classmethod
    def validate_tz_aware(cls, dt: datetime) -> datetime:
        if dt.tzinfo is None:
            raise ValueError("evaluated_at must be timezone-aware (e.g. UTC).")
        return dt
