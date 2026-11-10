"""Evidence quality assessment for RAMPART Guard Risk Assessment Engine.

Validates that observations contain sufficient sample sizes, window duration,
metric freshness, and required metrics before any risk policy evaluation occurs.
"""

from __future__ import annotations

from rampart.guard.models import EvidenceQuality, NormalizedObservation
from rampart.guard.policy import EvidencePolicy


def assess_evidence_quality(
    observation: NormalizedObservation,
    policy: EvidencePolicy,
) -> tuple[EvidenceQuality, list[str]]:
    """Assess whether observation evidence is sufficient for risk evaluation.

    Parameters
    ----------
    observation:
        Normalized observation for the window.
    policy:
        Configured evidence thresholds.

    Returns
    -------
    tuple[EvidenceQuality, list[str]]
        A tuple of (EvidenceQuality, list of failure reasons if insufficient).
    """
    reasons: list[str] = []

    # 1. Minimum control sample count
    if observation.control_sample_count < policy.min_control_samples:
        reasons.append(
            f"Control sample count ({observation.control_sample_count}) is below "
            f"minimum threshold ({policy.min_control_samples})."
        )

    # 2. Minimum treatment sample count
    if observation.treatment_sample_count < policy.min_treatment_samples:
        reasons.append(
            f"Treatment sample count ({observation.treatment_sample_count}) is below "
            f"minimum threshold ({policy.min_treatment_samples})."
        )

    # 3. Observation window completeness
    window_duration = (observation.window_end - observation.window_start).total_seconds()
    if window_duration < policy.min_window_duration_seconds:
        reasons.append(
            f"Window duration ({window_duration:.1f}s) is shorter than minimum required "
            f"duration ({policy.min_window_duration_seconds:.1f}s)."
        )

    # 4. Metric freshness
    if observation.data_freshness_seconds is not None:
        if observation.data_freshness_seconds > policy.max_metric_staleness_seconds:
            reasons.append(
                f"Data freshness lag ({observation.data_freshness_seconds:.1f}s) exceeds "
                f"maximum allowed staleness ({policy.max_metric_staleness_seconds:.1f}s)."
            )

    window_age = (observation.evaluated_at - observation.window_end).total_seconds()
    if window_age > policy.max_metric_staleness_seconds:
        reasons.append(
            f"Observation window ended {window_age:.1f}s before evaluation time, "
            f"exceeding staleness threshold ({policy.max_metric_staleness_seconds:.1f}s)."
        )

    # 5. Missing control or treatment measurements
    if policy.require_error_metrics:
        if observation.control_error_rate is None:
            reasons.append("Missing required control error rate observation.")
        if observation.treatment_error_rate is None:
            reasons.append("Missing required treatment error rate observation.")

    if policy.require_latency_metrics:
        if observation.control_p95_latency_ms is None:
            reasons.append("Missing required control p95 latency observation.")
        if observation.treatment_p95_latency_ms is None:
            reasons.append("Missing required treatment p95 latency observation.")

    if reasons:
        return EvidenceQuality.INSUFFICIENT, reasons

    return EvidenceQuality.SUFFICIENT, []

