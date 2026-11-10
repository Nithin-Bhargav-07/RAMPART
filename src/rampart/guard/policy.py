"""Policy definitions and validation for RAMPART Guard Risk Assessment Engine.

Configurable deterministic rules for:
- Evidence quality thresholds (sample counts, window completeness, freshness).
- Error-rate degradation (relative increase, absolute increase, hard caps, zero-control handling).
- Latency p95 degradation (relative increase, absolute increase, hard caps, baseline floors).
- Stateful decision parameters (consecutive breach requirements, recovery hysteresis, recommendation cooldown).
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator


class EvidencePolicy(BaseModel):
    """Thresholds determining whether observation data is sufficient for risk assessment."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    min_control_samples: int = Field(default=100, ge=1)
    min_treatment_samples: int = Field(default=100, ge=1)
    min_window_duration_seconds: float = Field(default=60.0, ge=0.0)
    max_metric_staleness_seconds: float = Field(default=300.0, ge=0.0)
    require_error_metrics: bool = True
    require_latency_metrics: bool = False


class ErrorRatePolicy(BaseModel):
    """Rules evaluating error-rate degradation between control and treatment."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    enabled: bool = True

    # Relative increase thresholds (e.g. 0.20 = +20% higher error rate than control)
    relative_warning_threshold: float = Field(default=0.20, ge=0.0)
    relative_critical_threshold: float = Field(default=0.50, ge=0.0)

    # Absolute increase thresholds (e.g. 0.02 = +2.0 percentage points)
    absolute_warning_threshold: float = Field(default=0.02, ge=0.0, le=1.0)
    absolute_critical_threshold: float = Field(default=0.05, ge=0.0, le=1.0)

    # Maximum acceptable absolute error rate for treatment regardless of control
    max_treatment_error_rate: float = Field(default=0.10, ge=0.0, le=1.0)

    # Minimum absolute error rate when control has 0% error rate before triggering relative breach
    zero_control_absolute_threshold: float = Field(default=0.01, ge=0.0, le=1.0)

    # Multiplier on warning threshold that must be cleared to count as recovered (hysteresis)
    recovery_hysteresis_factor: float = Field(default=0.80, gt=0.0, le=1.0)

    @model_validator(mode="after")
    def validate_threshold_order(self) -> ErrorRatePolicy:
        if self.relative_warning_threshold > self.relative_critical_threshold:
            raise ValueError(
                f"relative_warning_threshold ({self.relative_warning_threshold}) "
                f"cannot exceed relative_critical_threshold ({self.relative_critical_threshold})."
            )
        if self.absolute_warning_threshold > self.absolute_critical_threshold:
            raise ValueError(
                f"absolute_warning_threshold ({self.absolute_warning_threshold}) "
                f"cannot exceed absolute_critical_threshold ({self.absolute_critical_threshold})."
            )
        return self


class LatencyPolicy(BaseModel):
    """Rules evaluating p95 latency degradation between control and treatment."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    enabled: bool = True

    # Relative increase thresholds (e.g. 0.25 = +25% slower p95)
    relative_warning_threshold: float = Field(default=0.25, ge=0.0)
    relative_critical_threshold: float = Field(default=0.50, ge=0.0)

    # Absolute increase thresholds in milliseconds (e.g. +100ms)
    absolute_warning_increase_ms: float = Field(default=100.0, ge=0.0)
    absolute_critical_increase_ms: float = Field(default=300.0, ge=0.0)

    # Maximum acceptable absolute p95 latency in milliseconds regardless of control
    max_treatment_p95_ms: float = Field(default=2000.0, ge=0.0)

    # Baseline floor: if control p95 is below this floor, ignore relative increases unless absolute warning is breached
    min_control_latency_ms_for_relative: float = Field(default=20.0, ge=0.0)

    # Multiplier on warning threshold for hysteresis recovery
    recovery_hysteresis_factor: float = Field(default=0.80, gt=0.0, le=1.0)

    @model_validator(mode="after")
    def validate_threshold_order(self) -> LatencyPolicy:
        if self.relative_warning_threshold > self.relative_critical_threshold:
            raise ValueError(
                f"relative_warning_threshold ({self.relative_warning_threshold}) "
                f"cannot exceed relative_critical_threshold ({self.relative_critical_threshold})."
            )
        if self.absolute_warning_increase_ms > self.absolute_critical_increase_ms:
            raise ValueError(
                f"absolute_warning_increase_ms ({self.absolute_warning_increase_ms}) "
                f"cannot exceed absolute_critical_increase_ms ({self.absolute_critical_increase_ms})."
            )
        return self


class GuardPolicy(BaseModel):
    """Comprehensive policy combining evidence requirements, metric rules and state parameters."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    policy_id: str = Field(default="default_guard_policy", min_length=1)
    policy_version: str = Field(default="1.0.0", min_length=1)

    evidence: EvidencePolicy = Field(default_factory=EvidencePolicy)
    error_rate: ErrorRatePolicy = Field(default_factory=ErrorRatePolicy)
    latency: LatencyPolicy = Field(default_factory=LatencyPolicy)

    # Protection against single-window flapping
    consecutive_breaches_required: int = Field(default=2, ge=1)
    consecutive_recoveries_required: int = Field(default=2, ge=1)

    # Cooldown between repeating strong recommendations (in seconds)
    cooldown_seconds: float = Field(default=300.0, ge=0.0)

    def to_dict(self) -> dict[str, Any]:
        """Serialize policy to a dictionary."""
        return self.model_dump(mode="json")

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> GuardPolicy:
        """Hydrate policy from a dictionary."""
        return cls.model_validate(data)

