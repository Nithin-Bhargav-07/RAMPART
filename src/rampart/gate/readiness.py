"""Monitoring readiness validator for RAMPART Gate.

Evaluates monitoring capability states:
- AVAILABLE: Metric is actively published, fresh, and properly labeled by variant.
- MISSING: Required metric is not published or cannot be queried.
- STALE: Metric data exists but timestamp lag exceeds freshness thresholds.
- UNVERIFIED: Metric is declared in configuration but live telemetry has not been checked.

Also verifies treatment vs control attribution: metrics must be split by variant
to allow Guard to compute comparative degradation.
"""

from __future__ import annotations

from typing import Callable, Mapping

from rampart.gate.models import (
    MetricReadiness,
    MonitoringReadinessResult,
    ReadinessStatus,
    RolloutConfig,
)


def validate_monitoring_readiness(
    config: RolloutConfig,
    verified_metrics: Mapping[str, ReadinessStatus | MetricReadiness] | None = None,
    telemetry_verifier: Callable[[str], ReadinessStatus | MetricReadiness] | None = None,
) -> MonitoringReadinessResult:
    """Evaluate monitoring capability and readiness for proposed rollout configuration.

    Parameters
    ----------
    config:
        The proposed RolloutConfig containing required metrics and policies.
    verified_metrics:
        Optional pre-resolved mapping of metric names to readiness status or details.
    telemetry_verifier:
        Optional callable querying live telemetry status for a given metric name.

    Returns
    -------
    MonitoringReadinessResult
        Structured summary of metric readiness and telemetry status.
    """
    metric_readiness_list: list[MetricReadiness] = []
    missing_metrics: list[str] = []
    warnings: list[str] = []

    if not config.required_metrics:
        return MonitoringReadinessResult(
            overall_status=ReadinessStatus.MISSING,
            metrics=[],
            missing_metrics=[],
            warnings=[
                "No required metrics are configured; monitoring readiness cannot be verified."
            ],
        )

    for metric_name in config.required_metrics:
        readiness: MetricReadiness | None = None

        if verified_metrics is not None and metric_name in verified_metrics:
            raw = verified_metrics[metric_name]
            if isinstance(raw, MetricReadiness):
                readiness = raw
            elif isinstance(raw, ReadinessStatus):
                readiness = MetricReadiness(
                    metric_name=metric_name,
                    status=raw,
                    distinguishes_variants=True,
                    details=f"Metric '{metric_name}' status: {raw.value}.",
                )
        elif telemetry_verifier is not None:
            try:
                raw = telemetry_verifier(metric_name)
                if isinstance(raw, MetricReadiness):
                    readiness = raw
                elif isinstance(raw, ReadinessStatus):
                    readiness = MetricReadiness(
                        metric_name=metric_name,
                        status=raw,
                        distinguishes_variants=True,
                        details=f"Verifier reported status: {raw.value}.",
                    )
            except Exception as exc:  # noqa: BLE001
                readiness = MetricReadiness(
                    metric_name=metric_name,
                    status=ReadinessStatus.MISSING,
                    distinguishes_variants=False,
                    details=f"Verifier failed: {type(exc).__name__}.",
                )
        elif verified_metrics is not None and metric_name not in verified_metrics:
            readiness = MetricReadiness(
                metric_name=metric_name,
                status=ReadinessStatus.MISSING,
                distinguishes_variants=False,
                details=f"Required metric '{metric_name}' not found in telemetry registry.",
            )
        else:
            # verified_metrics is None and telemetry_verifier is None
            readiness = MetricReadiness(
                metric_name=metric_name,
                status=ReadinessStatus.UNVERIFIED,
                distinguishes_variants=True,
                details=(
                    f"Metric '{metric_name}' is declared in configuration but live telemetry "
                    "has not been verified."
                ),
            )

        assert readiness is not None  # Guaranteed by branches above

        # Check variant attribution. UNVERIFIED means attribution has not been
        # checked, so it must not be reported as a confirmed attribution failure.
        if (
            not readiness.distinguishes_variants
            and readiness.status in (ReadinessStatus.AVAILABLE, ReadinessStatus.STALE)
        ):
            warnings.append(
                f"Metric '{metric_name}' does not distinguish control vs treatment variants "
                "(missing variant label attribution)."
            )

        if readiness.status == ReadinessStatus.MISSING:
            missing_metrics.append(metric_name)
        elif readiness.status == ReadinessStatus.STALE:
            warnings.append(f"Metric '{metric_name}' telemetry is stale.")
        elif readiness.status == ReadinessStatus.UNVERIFIED:
            warnings.append(
                f"Metric '{metric_name}' telemetry is unverified against a live backend."
            )

        metric_readiness_list.append(readiness)

    # Determine overall status. Only metrics that were actually checked can be
    # declared as lacking variant attribution.
    unattributed_metrics = [
        m
        for m in metric_readiness_list
        if m.status in (ReadinessStatus.AVAILABLE, ReadinessStatus.STALE)
        and not m.distinguishes_variants
    ]
    if missing_metrics or unattributed_metrics:
        overall_status = ReadinessStatus.MISSING
    elif any(m.status == ReadinessStatus.STALE for m in metric_readiness_list):
        overall_status = ReadinessStatus.STALE
    elif any(m.status == ReadinessStatus.UNVERIFIED for m in metric_readiness_list):
        overall_status = ReadinessStatus.UNVERIFIED
    else:
        overall_status = ReadinessStatus.AVAILABLE

    return MonitoringReadinessResult(
        overall_status=overall_status,
        metrics=metric_readiness_list,
        missing_metrics=missing_metrics,
        warnings=warnings,
    )

