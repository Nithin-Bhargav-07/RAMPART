"""Histogram bucket suitability inspection for Prometheus latency metrics."""

from __future__ import annotations

import math
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class HistogramSuitabilityResult(BaseModel):
    """Result of analyzing histogram bucket configuration for a specific latency threshold."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    is_suitable: bool
    threshold_ms: float
    bucket_units: str  # "seconds" or "milliseconds"
    finite_buckets: List[float] = Field(default_factory=list)
    has_inf_bucket: bool = True
    surrounding_bucket_lower: Optional[float] = None
    surrounding_bucket_upper: Optional[float] = None
    relative_gap: Optional[float] = None
    warnings: List[str] = Field(default_factory=list)
    error_message: Optional[str] = None


def inspect_histogram_bucket_suitability(
    buckets: List[float | str],
    threshold_ms: float,
    *,
    max_relative_gap: float = 1.0,
    bucket_units: Optional[str] = None,
) -> HistogramSuitabilityResult:
    """Analyze whether Prometheus histogram buckets provide sufficient resolution for a threshold.

    Parameters
    ----------
    buckets:
        List of upper bounds ('le' labels) as floats or float-convertible strings (e.g. '+Inf').
    threshold_ms:
        The latency threshold in milliseconds (e.g., 250.0 for 250ms).
    max_relative_gap:
        Maximum allowed relative bucket gap `(upper - lower) / threshold`. Gaps wider
        than this cause excessive linear interpolation errors. Default 1.0 (100%).
    bucket_units:
        Optional explicit unit of buckets ('seconds' or 'milliseconds').
        If None, automatically inferred from bucket magnitudes.

    Returns
    -------
    HistogramSuitabilityResult
    """
    if threshold_ms <= 0:
        raise ValueError(f"Latency threshold must be positive (got {threshold_ms}).")

    # Parse and sort buckets
    finite_buckets_raw: list[float] = []
    has_inf = False

    for b in buckets:
        if isinstance(b, str) and (b == "+Inf" or b.lower() == "inf"):
            has_inf = True
            continue
        try:
            val = float(b)
            if math.isinf(val):
                has_inf = True
            elif not math.isnan(val) and val >= 0:
                finite_buckets_raw.append(val)
        except (ValueError, TypeError):
            continue

    finite_buckets = sorted(set(finite_buckets_raw))

    if not finite_buckets:
        return HistogramSuitabilityResult(
            is_suitable=False,
            threshold_ms=threshold_ms,
            bucket_units=bucket_units or "unknown",
            finite_buckets=[],
            has_inf_bucket=has_inf,
            warnings=["No finite histogram buckets detected in Prometheus metric."],
            error_message="Histogram contains no finite buckets.",
        )

    # Incur unit inference: if max bucket <= 120 and threshold >= 1, buckets are seconds
    detected_units = bucket_units
    if not detected_units:
        if max(finite_buckets) <= 120.0 and threshold_ms >= 5.0:
            detected_units = "seconds"
        else:
            detected_units = "milliseconds"

    # Convert threshold to match bucket units
    threshold_in_bucket_units = (
        threshold_ms / 1000.0 if detected_units == "seconds" else threshold_ms
    )

    warnings: list[str] = []
    is_suitable = True
    error_message: Optional[str] = None

    min_bucket = finite_buckets[0]
    max_bucket = finite_buckets[-1]

    # 1. Check if threshold is below the smallest bucket
    if threshold_in_bucket_units < min_bucket:
        warnings.append(
            f"Threshold ({threshold_ms:.1f}ms) is below the smallest histogram bucket "
            f"({min_bucket * (1000 if detected_units == 'seconds' else 1):.1f}ms). "
            "Linear interpolation between 0 and min_bucket may produce imprecise quantiles."
        )

    # 2. Check if threshold is above the largest finite bucket
    if threshold_in_bucket_units > max_bucket:
        is_suitable = False
        error_message = (
            f"Threshold ({threshold_ms:.1f}ms) exceeds the maximum finite histogram bucket "
            f"({max_bucket * (1000 if detected_units == 'seconds' else 1):.1f}ms). "
            "Prometheus cannot interpolate quantiles in the '+Inf' bucket, making breach detection impossible."
        )
        return HistogramSuitabilityResult(
            is_suitable=False,
            threshold_ms=threshold_ms,
            bucket_units=detected_units,
            finite_buckets=finite_buckets,
            has_inf_bucket=has_inf,
            surrounding_bucket_lower=max_bucket,
            surrounding_bucket_upper=None,
            relative_gap=None,
            warnings=warnings,
            error_message=error_message,
        )

    # 3. Find surrounding buckets [b_lower, b_upper]
    b_lower = 0.0
    b_upper = max_bucket

    for b in finite_buckets:
        if b < threshold_in_bucket_units:
            b_lower = b
        elif b >= threshold_in_bucket_units:
            b_upper = b
            break

    # Calculate relative gap
    relative_gap = (b_upper - b_lower) / threshold_in_bucket_units

    if relative_gap > max_relative_gap:
        warnings.append(
            f"Histogram bucket resolution near threshold is coarse: gap between "
            f"{b_lower * (1000 if detected_units == 'seconds' else 1):.1f}ms and "
            f"{b_upper * (1000 if detected_units == 'seconds' else 1):.1f}ms is "
            f"{relative_gap * 100:.1f}% of threshold value (max allowed {max_relative_gap * 100:.0f}%)."
        )

    return HistogramSuitabilityResult(
        is_suitable=is_suitable,
        threshold_ms=threshold_ms,
        bucket_units=detected_units,
        finite_buckets=finite_buckets,
        has_inf_bucket=has_inf,
        surrounding_bucket_lower=b_lower,
        surrounding_bucket_upper=b_upper,
        relative_gap=round(relative_gap, 4),
        warnings=warnings,
        error_message=error_message,
    )

