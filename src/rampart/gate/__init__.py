"""RAMPART Gate — Pre-Rollout Validation Engine.

Provides pre-rollout validation of proposed feature flag rollouts:
- Configuration validation (allocations, variants, allowlists, PII guards).
- Monitoring readiness verification (availability, attribution, freshness).
- Deterministic failure scenarios simulated against the real GuardEngine.
- Explainable GateAssessment outputs with READY, WARNING, or BLOCKED status.
"""

from __future__ import annotations

from rampart.gate.engine import GateEngine
from rampart.gate.models import (
    ConfigValidationResult,
    GateAssessment,
    GateStatus,
    MetricReadiness,
    MonitoringReadinessResult,
    ReadinessStatus,
    RolloutConfig,
    ScenarioId,
    ScenarioResult,
    ValidationIssue,
    VariantAllocation,
)
from rampart.gate.readiness import validate_monitoring_readiness
from rampart.gate.scenarios import execute_all_scenarios, run_scenario
from rampart.gate.validator import validate_configuration

__all__ = [
    "ConfigValidationResult",
    "GateAssessment",
    "GateEngine",
    "GateStatus",
    "MetricReadiness",
    "MonitoringReadinessResult",
    "ReadinessStatus",
    "RolloutConfig",
    "ScenarioId",
    "ScenarioResult",
    "ValidationIssue",
    "VariantAllocation",
    "execute_all_scenarios",
    "run_scenario",
    "validate_configuration",
    "validate_monitoring_readiness",
]

