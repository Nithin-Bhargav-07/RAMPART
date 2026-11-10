"""Metric risk evaluators for RAMPART Guard Risk Assessment Engine.

Deterministic, pure evaluation functions for:
- Error-rate degradation.
- Latency p95 degradation.
- Combined multi-signal risk aggregation.
"""

from __future__ import annotations

from rampart.guard.models import (
    MetricEvaluation,
    NormalizedObservation,
    RiskSeverity,
    TriggeredRule,
)
from rampart.guard.policy import ErrorRatePolicy, LatencyPolicy


def evaluate_error_rate(
    observation: NormalizedObservation,
    policy: ErrorRatePolicy,
) -> MetricEvaluation:
    """Evaluate error rate degradation between control and treatment."""
    if not policy.enabled or observation.control_error_rate is None or observation.treatment_error_rate is None:
        return MetricEvaluation(
            metric_name="error_rate",
            severity=RiskSeverity.NONE,
            control_value=observation.control_error_rate,
            treatment_value=observation.treatment_error_rate,
        )

    ctrl = observation.control_error_rate
    trt = observation.treatment_error_rate
    delta_abs = trt - ctrl
    delta_rel: float | None = None
    if ctrl > 0:
        delta_rel = delta_abs / ctrl

    rules: list[TriggeredRule] = []

    # 1. Hard maximum cap on treatment error rate
    if trt >= policy.max_treatment_error_rate:
        rules.append(
            TriggeredRule(
                rule_id="ERR_MAX_TREATMENT_CRITICAL",
                metric_name="error_rate",
                severity=RiskSeverity.CRITICAL,
                observed_value=trt,
                threshold=policy.max_treatment_error_rate,
                message=(
                    f"Treatment error rate ({trt:.1%}) reached or exceeded absolute "
                    f"critical limit ({policy.max_treatment_error_rate:.1%})."
                ),
            )
        )

    # 2. Critical absolute increase
    if delta_abs >= policy.absolute_critical_threshold:
        rules.append(
            TriggeredRule(
                rule_id="ERR_ABS_CRITICAL",
                metric_name="error_rate",
                severity=RiskSeverity.CRITICAL,
                observed_value=delta_abs,
                threshold=policy.absolute_critical_threshold,
                message=(
                    f"Treatment error rate increased by {delta_abs:+.2%} absolute, "
                    f"exceeding critical threshold (+{policy.absolute_critical_threshold:.2%})."
                ),
            )
        )

    # 3. Critical relative increase (when control > 0 and absolute increase is positive)
    if (
        ctrl > 0
        and delta_rel is not None
        and delta_rel >= policy.relative_critical_threshold
        and delta_abs > 0
    ):
        rules.append(
            TriggeredRule(
                rule_id="ERR_REL_CRITICAL",
                metric_name="error_rate",
                severity=RiskSeverity.CRITICAL,
                observed_value=delta_rel,
                threshold=policy.relative_critical_threshold,
                message=(
                    f"Treatment error rate increased by {delta_rel:+.1%} relative to control "
                    f"({ctrl:.2%} -> {trt:.2%}), exceeding critical threshold (+{policy.relative_critical_threshold:.1%})."
                ),
            )
        )

    # 4. Warning absolute increase
    if delta_abs >= policy.absolute_warning_threshold and not any(
        r.rule_id == "ERR_ABS_CRITICAL" for r in rules
    ):
        rules.append(
            TriggeredRule(
                rule_id="ERR_ABS_WARNING",
                metric_name="error_rate",
                severity=RiskSeverity.AT_RISK,
                observed_value=delta_abs,
                threshold=policy.absolute_warning_threshold,
                message=(
                    f"Treatment error rate increased by {delta_abs:+.2%} absolute, "
                    f"exceeding warning threshold (+{policy.absolute_warning_threshold:.2%})."
                ),
            )
        )

    # 5. Warning relative increase
    if (
        ctrl > 0
        and delta_rel is not None
        and delta_rel >= policy.relative_warning_threshold
        and delta_abs > 0
        and not any(r.rule_id == "ERR_REL_CRITICAL" for r in rules)
    ):
        rules.append(
            TriggeredRule(
                rule_id="ERR_REL_WARNING",
                metric_name="error_rate",
                severity=RiskSeverity.AT_RISK,
                observed_value=delta_rel,
                threshold=policy.relative_warning_threshold,
                message=(
                    f"Treatment error rate increased by {delta_rel:+.1%} relative to control "
                    f"({ctrl:.2%} -> {trt:.2%}), exceeding warning threshold (+{policy.relative_warning_threshold:.1%})."
                ),
            )
        )

    # 6. Zero-control baseline handling: when control is 0% and treatment is non-zero
    if ctrl == 0.0 and trt >= policy.zero_control_absolute_threshold:
        if trt >= policy.absolute_critical_threshold:
            rules.append(
                TriggeredRule(
                    rule_id="ERR_ZERO_CTRL_CRITICAL",
                    metric_name="error_rate",
                    severity=RiskSeverity.CRITICAL,
                    observed_value=trt,
                    threshold=policy.absolute_critical_threshold,
                    message=(
                        f"Control has 0.0% error rate while treatment has {trt:.2%}, "
                        f"exceeding critical threshold ({policy.absolute_critical_threshold:.2%})."
                    ),
                )
            )
        elif not any(r.rule_id == "ERR_ABS_WARNING" for r in rules):
            rules.append(
                TriggeredRule(
                    rule_id="ERR_ZERO_CTRL_WARNING",
                    metric_name="error_rate",
                    severity=RiskSeverity.AT_RISK,
                    observed_value=trt,
                    threshold=policy.zero_control_absolute_threshold,
                    message=(
                        f"Control has 0.0% error rate while treatment has {trt:.2%}, "
                        f"exceeding minimum noise threshold ({policy.zero_control_absolute_threshold:.2%})."
                    ),
                )
            )

    severity = RiskSeverity.NONE
    if any(r.severity == RiskSeverity.CRITICAL for r in rules):
        severity = RiskSeverity.CRITICAL
    elif any(r.severity == RiskSeverity.AT_RISK for r in rules):
        severity = RiskSeverity.AT_RISK

    return MetricEvaluation(
        metric_name="error_rate",
        severity=severity,
        control_value=ctrl,
        treatment_value=trt,
        absolute_difference=delta_abs,
        relative_difference=delta_rel,
        triggered_rules=rules,
    )


def evaluate_latency_p95(
    observation: NormalizedObservation,
    policy: LatencyPolicy,
) -> MetricEvaluation | None:
    """Evaluate p95 latency degradation between control and treatment."""
    if (
        not policy.enabled
        or observation.control_p95_latency_ms is None
        or observation.treatment_p95_latency_ms is None
    ):
        return None

    ctrl = observation.control_p95_latency_ms
    trt = observation.treatment_p95_latency_ms
    delta_abs = trt - ctrl
    delta_rel: float | None = None
    if ctrl > 0:
        delta_rel = delta_abs / ctrl

    rules: list[TriggeredRule] = []

    # 1. Hard maximum cap on treatment p95 latency
    if trt >= policy.max_treatment_p95_ms:
        rules.append(
            TriggeredRule(
                rule_id="LAT_MAX_TREATMENT_CRITICAL",
                metric_name="latency_p95",
                severity=RiskSeverity.CRITICAL,
                observed_value=trt,
                threshold=policy.max_treatment_p95_ms,
                message=(
                    f"Treatment p95 latency ({trt:.1f}ms) reached or exceeded absolute "
                    f"critical limit ({policy.max_treatment_p95_ms:.1f}ms)."
                ),
            )
        )

    # 2. Critical absolute increase
    if delta_abs >= policy.absolute_critical_increase_ms:
        rules.append(
            TriggeredRule(
                rule_id="LAT_ABS_CRITICAL",
                metric_name="latency_p95",
                severity=RiskSeverity.CRITICAL,
                observed_value=delta_abs,
                threshold=policy.absolute_critical_increase_ms,
                message=(
                    f"Treatment p95 latency increased by {delta_abs:+.1f}ms, "
                    f"exceeding critical threshold (+{policy.absolute_critical_increase_ms:.1f}ms)."
                ),
            )
        )

    # 3. Critical relative increase
    if (
        ctrl >= policy.min_control_latency_ms_for_relative
        and delta_rel is not None
        and delta_rel >= policy.relative_critical_threshold
    ):
        rules.append(
            TriggeredRule(
                rule_id="LAT_REL_CRITICAL",
                metric_name="latency_p95",
                severity=RiskSeverity.CRITICAL,
                observed_value=delta_rel,
                threshold=policy.relative_critical_threshold,
                message=(
                    f"Treatment p95 latency increased by {delta_rel:+.1%} relative to control "
                    f"({ctrl:.1f}ms -> {trt:.1f}ms), exceeding critical threshold (+{policy.relative_critical_threshold:.1%})."
                ),
            )
        )

    # 4. Warning absolute increase
    if delta_abs >= policy.absolute_warning_increase_ms and not any(
        r.rule_id == "LAT_ABS_CRITICAL" for r in rules
    ):
        rules.append(
            TriggeredRule(
                rule_id="LAT_ABS_WARNING",
                metric_name="latency_p95",
                severity=RiskSeverity.AT_RISK,
                observed_value=delta_abs,
                threshold=policy.absolute_warning_increase_ms,
                message=(
                    f"Treatment p95 latency increased by {delta_abs:+.1f}ms, "
                    f"exceeding warning threshold (+{policy.absolute_warning_increase_ms:.1f}ms)."
                ),
            )
        )

    # 5. Warning relative increase
    if (
        ctrl >= policy.min_control_latency_ms_for_relative
        and delta_rel is not None
        and delta_rel >= policy.relative_warning_threshold
        and not any(r.rule_id == "LAT_REL_CRITICAL" for r in rules)
    ):
        rules.append(
            TriggeredRule(
                rule_id="LAT_REL_WARNING",
                metric_name="latency_p95",
                severity=RiskSeverity.AT_RISK,
                observed_value=delta_rel,
                threshold=policy.relative_warning_threshold,
                message=(
                    f"Treatment p95 latency increased by {delta_rel:+.1%} relative to control "
                    f"({ctrl:.1f}ms -> {trt:.1f}ms), exceeding warning threshold (+{policy.relative_warning_threshold:.1%})."
                ),
            )
        )

    severity = RiskSeverity.NONE
    if any(r.severity == RiskSeverity.CRITICAL for r in rules):
        severity = RiskSeverity.CRITICAL
    elif any(r.severity == RiskSeverity.AT_RISK for r in rules):
        severity = RiskSeverity.AT_RISK

    return MetricEvaluation(
        metric_name="latency_p95",
        severity=severity,
        control_value=ctrl,
        treatment_value=trt,
        absolute_difference=delta_abs,
        relative_difference=delta_rel,
        triggered_rules=rules,
    )
