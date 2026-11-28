"""Pre-rollout validation engine for RAMPART Gate.

Orchestrates the three core pre-rollout validation stages:
1. Static Configuration Validation: checks allocations, variants, allowlists, and bounds.
2. Monitoring Readiness Validation: verifies metric availability, freshness, and attribution.
3. Scenario Validation: runs 6 deterministic failure simulations through GuardEngine.

Produces structured, explainable GateAssessment reports with overall GateStatus:
- READY: All checks pass, all scenarios pass Guard evaluation, telemetry available.
- WARNING: Configuration valid and scenarios pass, but unverified or stale telemetry exists.
- BLOCKED: Configuration errors, missing required monitoring, or scenario failures detected.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable, Iterable, Mapping
from uuid import uuid4

from rampart.gate.models import (
    GateAssessment,
    GateStatus,
    MetricReadiness,
    ReadinessStatus,
    RolloutConfig,
)
from rampart.gate.readiness import validate_monitoring_readiness
from rampart.gate.scenarios import execute_all_scenarios
from rampart.gate.validator import validate_configuration


class GateEngine:
    """RAMPART Gate Pre-Rollout Validation Engine."""

    def __init__(
        self,
        allowed_features: Iterable[str] | None = None,
        allowed_variants: Iterable[str] | None = None,
        strict_readiness: bool = False,
    ) -> None:
        """Initialize GateEngine with optional allowlists and strictness flags.

        Parameters
        ----------
        allowed_features:
            Optional registry of allowed feature flag names.
        allowed_variants:
            Optional registry of allowed variant names.
        strict_readiness:
            When True, STALE or UNVERIFIED telemetry will produce BLOCKED instead of WARNING.
        """
        self.allowed_features = frozenset(allowed_features) if allowed_features is not None else None
        self.allowed_variants = frozenset(allowed_variants) if allowed_variants is not None else None
        self.strict_readiness = strict_readiness

    def evaluate(
        self,
        config: RolloutConfig,
        verified_metrics: Mapping[str, ReadinessStatus | MetricReadiness] | None = None,
        telemetry_verifier: Callable[[str], ReadinessStatus | MetricReadiness] | None = None,
        now: datetime | None = None,
    ) -> GateAssessment:
        """Perform comprehensive pre-rollout validation of a proposed rollout.

        Parameters
        ----------
        config:
            The proposed RolloutConfig to evaluate.
        verified_metrics:
            Optional pre-resolved mapping of metric statuses.
        telemetry_verifier:
            Optional callable querying live telemetry status.
        now:
            Optional UTC timestamp for evaluation.

        Returns
        -------
        GateAssessment
            Structured validation report detailing configuration, readiness,
            scenario outcomes, and overall GateStatus.
        """
        eval_time = now or datetime.now(timezone.utc)
        if eval_time.tzinfo is None:
            eval_time = eval_time.replace(tzinfo=timezone.utc)

        blocking_reasons: list[str] = []
        warnings: list[str] = []

        # Stage 1: Static Configuration Validation
        config_result = validate_configuration(
            config,
            allowed_features=self.allowed_features,
            allowed_variants=self.allowed_variants,
        )

        for err in config_result.errors:
            blocking_reasons.append(f"[CONFIG_ERROR] {err.message}")

        for warn in config_result.warnings:
            warnings.append(f"[CONFIG_WARNING] {warn.message}")

        # Stage 2: Monitoring Readiness Validation
        readiness_result = validate_monitoring_readiness(
            config,
            verified_metrics=verified_metrics,
            telemetry_verifier=telemetry_verifier,
        )

        if readiness_result.missing_metrics:
            blocking_reasons.append(
                f"[MONITORING_MISSING] Required metrics not available: "
                f"{', '.join(sorted(readiness_result.missing_metrics))}."
            )

        # Only metrics that were actually checked can be declared as lacking
        # attribution; UNVERIFIED means attribution was never evaluated.
        unattributed = [
            m.metric_name
            for m in readiness_result.metrics
            if not m.distinguishes_variants
            and m.status in (ReadinessStatus.AVAILABLE, ReadinessStatus.STALE)
        ]
        if unattributed:
            blocking_reasons.append(
                f"[MONITORING_ATTRIBUTION] Metrics lack variant attribution: "
                f"{', '.join(sorted(unattributed))}."
            )

        if readiness_result.overall_status == ReadinessStatus.STALE:
            msg = "[MONITORING_STALE] Required telemetry is stale; metrics lag exceeds freshness thresholds."
            if self.strict_readiness:
                blocking_reasons.append(msg + " (strict mode enabled)")
            else:
                warnings.append(msg)

        if readiness_result.overall_status == ReadinessStatus.UNVERIFIED:
            msg = "[MONITORING_UNVERIFIED] Live telemetry has not been verified against an active backend."
            if self.strict_readiness:
                blocking_reasons.append(msg + " (strict mode enabled)")
            else:
                warnings.append(msg)

        for w in readiness_result.warnings:
            if w not in warnings:
                warnings.append(w)

        # Stage 3: Scenario Validation (runs through real GuardEngine)
        scenario_results = execute_all_scenarios(config, now=eval_time)

        for sc in scenario_results:
            if not sc.passed:
                blocking_reasons.append(
                    f"[SCENARIO_FAILURE] Pre-rollout scenario '{sc.scenario_id.value}' failed: "
                    f"expected Guard {sc.expected_guard_status.value}, but got {sc.actual_guard_status.value}."
                )

        # Synthesize Overall Status
        if blocking_reasons:
            status = GateStatus.BLOCKED
            explanation = (
                f"Gate validation BLOCKED rollout for feature '{config.feature_name}' "
                f"({len(blocking_reasons)} blocking reason(s), {len(warnings)} warning(s))."
            )
        elif warnings:
            status = GateStatus.WARNING
            explanation = (
                f"Gate validation passed with WARNING for feature '{config.feature_name}' "
                f"({len(warnings)} non-blocking warning(s)). All scenarios passed Guard evaluation."
            )
        else:
            status = GateStatus.READY
            explanation = (
                f"Gate validation READY for feature '{config.feature_name}'. "
                "Configuration is valid, monitoring is available, and all pre-rollout scenarios passed."
            )

        return GateAssessment(
            assessment_id=str(uuid4()),
            feature_name=config.feature_name,
            experiment_id=config.experiment_id,
            environment=config.environment,
            config_fingerprint=config.config_fingerprint,
            evaluated_at=eval_time,
            status=status,
            config_validation=config_result,
            monitoring_readiness=readiness_result,
            scenario_results=scenario_results,
            warnings=warnings,
            blocking_reasons=blocking_reasons,
            guard_policy_version=config.guard_policy.policy_version,
            explanation=explanation,
        )

