"""Domain models and value objects for RAMPART Guard Risk Assessment Engine.

Defines:
- Status, evidence quality, recommendation, and severity enumerations.
- NormalizedObservation: Pydantic input model for rollout observations.
- MetricEvaluation: evaluation outcome for an individual metric.
- TriggeredRule: specific policy rule that fired.
- GuardAssessment: deterministic, explainable risk assessment output.
"""

from __future__ import annotations

import enum
import re
from datetime import datetime
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator, model_validator


# ── Enumerations ─────────────────────────────────────────────────────────────

class GuardStatus(str, enum.Enum):
    """Overall status of a feature flag rollout or experiment."""

    HEALTHY = "HEALTHY"
    AT_RISK = "AT_RISK"
    CRITICAL = "CRITICAL"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"


class EvidenceQuality(str, enum.Enum):
    """Quality of evidence supporting a risk assessment."""

    SUFFICIENT = "SUFFICIENT"
    INSUFFICIENT = "INSUFFICIENT"


class Recommendation(str, enum.Enum):
    """Operator recommendation produced by the Guard engine.

    Recommendations only; RAMPART never executes mutations or rollbacks automatically.
    """

    CONTINUE = "CONTINUE"
    INVESTIGATE = "INVESTIGATE"
    PAUSE_ROLLOUT = "PAUSE_ROLLOUT"
    ROLLBACK_RECOMMENDED = "ROLLBACK_RECOMMENDED"


class RiskSeverity(str, enum.Enum):
    """Severity of a detected risk signal."""

    NONE = "NONE"
    AT_RISK = "AT_RISK"
    CRITICAL = "CRITICAL"


# Regex to detect potential sensitive data (email, tokens, URLs)
_SENSITIVE_PATTERNS = [
    re.compile(r"@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"),  # email address
    re.compile(r"https?://", re.IGNORECASE),          # URLs
    re.compile(r"(sk_live|sk_test|bearer\s+[a-z0-9_-]+)", re.IGNORECASE),  # tokens
]


# ── Normalized Observation Model ──────────────────────────────────────────────

class NormalizedObservation(BaseModel):
    """Normalized observation input representing a single evaluation window.

    Decoupled from Prometheus and Flagsmith SDK representations.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    feature_name: str = Field(..., min_length=1, max_length=128)
    experiment_id: str = Field(..., min_length=1, max_length=128)
    control_variant: str = Field(..., min_length=1, max_length=64)
    treatment_variant: str = Field(..., min_length=1, max_length=64)

    window_start: datetime
    window_end: datetime
    evaluated_at: datetime

    control_sample_count: int = Field(..., ge=0)
    treatment_sample_count: int = Field(..., ge=0)

    # Optional error counts and rates
    control_error_count: int | None = Field(default=None, ge=0)
    treatment_error_count: int | None = Field(default=None, ge=0)
    control_error_rate: float | None = Field(default=None, ge=0.0, le=1.0)
    treatment_error_rate: float | None = Field(default=None, ge=0.0, le=1.0)

    # Optional p95 latency in milliseconds
    control_p95_latency_ms: float | None = Field(default=None, ge=0.0)
    treatment_p95_latency_ms: float | None = Field(default=None, ge=0.0)

    # Metadata & Freshness
    data_freshness_seconds: float | None = Field(default=None, ge=0.0)
    source: str = Field(default="normalized", max_length=64)

    @field_validator("window_start", "window_end", "evaluated_at")
    @classmethod
    def validate_tz_aware(cls, dt: datetime) -> datetime:
        """Enforce UTC-aware timestamps."""
        if dt.tzinfo is None:
            raise ValueError("Timestamps must be timezone-aware (e.g. UTC).")
        return dt

    @field_validator("feature_name", "experiment_id", "control_variant", "treatment_variant")
    @classmethod
    def validate_no_pii_or_tokens(cls, v: str) -> str:
        """Ensure string identifiers do not contain email addresses, tokens or URLs."""
        for pattern in _SENSITIVE_PATTERNS:
            if pattern.search(v):
                raise ValueError("Identifier contains potentially sensitive pattern (email, token, or URL).")
        return v.strip()

    @model_validator(mode="before")
    @classmethod
    def derive_error_rates(cls, data: Any) -> Any:
        """Validate counts and derive error rates from error counts if not directly provided."""
        if isinstance(data, dict):
            ctrl_samples = data.get("control_sample_count")
            ctrl_count = data.get("control_error_count")
            ctrl_rate = data.get("control_error_rate")
            if ctrl_count is not None and ctrl_samples is not None and ctrl_count > ctrl_samples:
                raise ValueError(
                    f"control_error_count ({ctrl_count}) cannot exceed "
                    f"control_sample_count ({ctrl_samples})."
                )

            trt_samples = data.get("treatment_sample_count")
            trt_count = data.get("treatment_error_count")
            trt_rate = data.get("treatment_error_rate")
            if trt_count is not None and trt_samples is not None and trt_count > trt_samples:
                raise ValueError(
                    f"treatment_error_count ({trt_count}) cannot exceed "
                    f"treatment_sample_count ({trt_samples})."
                )

            if ctrl_rate is None and ctrl_count is not None and ctrl_samples is not None:
                data["control_error_rate"] = (
                    ctrl_count / ctrl_samples if ctrl_samples > 0 else 0.0
                )
            if trt_rate is None and trt_count is not None and trt_samples is not None:
                data["treatment_error_rate"] = (
                    trt_count / trt_samples if trt_samples > 0 else 0.0
                )
        return data

    @model_validator(mode="after")
    def validate_observation_consistency(self) -> NormalizedObservation:
        """Validate logical temporal consistency and verify rate/count consistency."""
        if self.window_start >= self.window_end:
            raise ValueError(
                f"window_start ({self.window_start.isoformat()}) must be before "
                f"window_end ({self.window_end.isoformat()})."
            )

        # Error count vs sample count consistency
        if self.control_error_count is not None and self.control_error_count > self.control_sample_count:
            raise ValueError(
                f"control_error_count ({self.control_error_count}) cannot exceed "
                f"control_sample_count ({self.control_sample_count})."
            )
        if self.treatment_error_count is not None and self.treatment_error_count > self.treatment_sample_count:
            raise ValueError(
                f"treatment_error_count ({self.treatment_error_count}) cannot exceed "
                f"treatment_sample_count ({self.treatment_sample_count})."
            )

        # Check rate vs count consistency if both were explicitly supplied
        if self.control_error_count is not None and self.control_error_rate is not None:
            if self.control_sample_count > 0:
                expected = self.control_error_count / self.control_sample_count
                if abs(expected - self.control_error_rate) > 1e-4:
                    raise ValueError(
                        f"Inconsistent control error rate ({self.control_error_rate}) "
                        f"and count/samples ({expected})."
                    )

        if self.treatment_error_count is not None and self.treatment_error_rate is not None:
            if self.treatment_sample_count > 0:
                expected = self.treatment_error_count / self.treatment_sample_count
                if abs(expected - self.treatment_error_rate) > 1e-4:
                    raise ValueError(
                        f"Inconsistent treatment error rate ({self.treatment_error_rate}) "
                        f"and count/samples ({expected})."
                    )

        return self

    @property
    def window_key(self) -> str:
        """Deterministic identity for this observation window."""
        return (
            f"{self.feature_name}:{self.experiment_id}:{self.control_variant}:"
            f"{self.treatment_variant}:{self.window_start.isoformat()}:{self.window_end.isoformat()}"
        )


# ── Assessment & Evaluation Models ───────────────────────────────────────────

class TriggeredRule(BaseModel):
    """Specific policy rule triggered during evaluation."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    rule_id: str
    metric_name: str
    severity: RiskSeverity
    observed_value: float
    threshold: float
    message: str


class MetricEvaluation(BaseModel):
    """Detailed evaluation result for an individual metric."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    metric_name: str
    severity: RiskSeverity
    control_value: float | None = None
    treatment_value: float | None = None
    absolute_difference: float | None = None
    relative_difference: float | None = None
    triggered_rules: list[TriggeredRule] = Field(default_factory=list)


class GuardAssessment(BaseModel):
    """Complete, explainable risk assessment output."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    assessment_id: str = Field(default_factory=lambda: str(uuid4()))
    feature_name: str
    experiment_id: str
    control_variant: str
    treatment_variant: str
    evaluated_at: datetime
    window_start: datetime
    window_end: datetime

    status: GuardStatus
    evidence_quality: EvidenceQuality
    recommendation: Recommendation

    @computed_field
    @property
    def overall_status(self) -> GuardStatus:
        """Alias for status, maintaining uniform field naming across Guard and Gate."""
        return self.status

    metric_evaluations: list[MetricEvaluation] = Field(default_factory=list)
    triggered_rules: list[TriggeredRule] = Field(default_factory=list)
    reasons: list[str] = Field(default_factory=list)

    policy_version: str
    sample_counts: dict[str, int] = Field(default_factory=dict)
    consecutive_breaches: int = 0
    consecutive_recoveries: int = 0
    is_duplicate_window: bool = False
