"""RAMPART Prometheus Metrics Integration (Component 2 — Stage 2).

Provides bounded, variant-aware Prometheus metrics collection for Flagsmith feature
evaluations and HTTP request observations.

Design principles
-----------------
1. Strict cardinality controls:
   - Explicit feature-name allowlists required.
   - Per-feature variant allowlists supported.
   - Unknown variants mapped to the bounded "unrecognised" label.
   - Unapproved feature names rejected or safely dropped.
   - Configurable limits on feature count, variant count, and label length.
2. Security & privacy:
   - Zero user identifiers, identity IDs, traits, emails, request IDs, or
     arbitrary flag values in metric names or labels.
   - Metric dimensions are strictly bounded to (feature, state, variant, outcome).
3. Custom CollectorRegistry:
   - Avoids relying on the global prometheus_client REGISTRY.
   - Metrics are registered once per registry; multiple RampartMetrics instances
     sharing a registry reuse existing collectors rather than re-registering.
4. HTTP outcome classification:
   - Collects HTTP request counts and request duration histograms.
   - Classifies outcomes into "http_success" (1xx-3xx) and "http_error" (4xx-5xx,
     unhandled exceptions, transport aborts).
   - HTTP success is strictly an HTTP-level observation, never treated as proof
     that a feature treatment performed well.
5. Deduplication:
   - A single request is never counted multiple times for the same feature/variant.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Histogram,
    generate_latest,
)

__all__ = [
    "CONTENT_TYPE_LATEST",
    "DEFAULT_HISTOGRAM_BUCKETS",
    "OUTCOME_HTTP_ERROR",
    "OUTCOME_HTTP_SUCCESS",
    "RampartMetrics",
    "RampartMetricsConfig",
    "classify_http_outcome",
    "generate_latest",
]

from rampart.snapshot import (
    _RESERVED_LABELS,
    EvaluationSnapshot,
    VariantState,
)

logger = logging.getLogger(__name__)

# Bounded HTTP outcome labels
OUTCOME_HTTP_SUCCESS: str = "http_success"
OUTCOME_HTTP_ERROR: str = "http_error"

# Default Prometheus HTTP duration histogram buckets (seconds)
DEFAULT_HISTOGRAM_BUCKETS: tuple[float, ...] = (
    0.005,
    0.01,
    0.025,
    0.05,
    0.075,
    0.1,
    0.25,
    0.5,
    0.75,
    1.0,
    2.5,
    5.0,
    7.5,
    10.0,
)

# Standard Prometheus label name format
_LABEL_NAME_PATTERN = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*$")


def classify_http_outcome(status_code: int | None) -> str:
    """Classify an HTTP status code into bounded outcome labels.

    Parameters
    ----------
    status_code:
        The HTTP response status code (e.g. 200, 404, 500), or None if the request
        aborted or raised an unhandled exception before response headers were sent.

    Returns
    -------
    str
        ``"http_success"`` for status codes 100-399.
        ``"http_error"`` for status codes 400-599 or None.
    """
    if status_code is None or status_code >= 400:
        return OUTCOME_HTTP_ERROR
    return OUTCOME_HTTP_SUCCESS


@dataclass(frozen=True)
class RampartMetricsConfig:
    """Configuration and cardinality limits for RAMPART Prometheus metrics.

    Parameters
    ----------
    allowed_features:
        Explicit allowlist of feature names permitted to emit metric series.
        Must not be empty.
    feature_variants:
        Optional mapping of feature name to its allowed variant keys. If specified,
        any variant evaluated for that feature not in this set is mapped to
        ``"unrecognised"``.
    allowed_variants:
        Optional fallback allowlist of variant keys applied to any feature not
        explicitly configured in ``feature_variants``.
    primary_feature:
        Optional primary feature name for request-level metric attribution.
        If specified, request counts and latencies are only attributed to this
        feature when present in request evaluations.
    max_features:
        Maximum number of features permitted in the allowlist. Defaults to 100.
    max_variants_per_feature:
        Maximum number of variants permitted per feature. Defaults to 20.
    max_label_length:
        Maximum character length of any label value. Defaults to 64.
    max_features_per_request:
        Maximum number of distinct feature/variant pairs attributed to a single
        HTTP request when multiple features are evaluated. Defaults to 5.
    unapproved_feature_handling:
        How to handle evaluations of features not in ``allowed_features``.
        ``"drop"`` (default): safely skip recording metrics and log a warning.
        ``"reject"``: raise a ValueError.
    histogram_buckets:
        Buckets for the HTTP request duration histogram.
    record_uninstrumented_requests:
        Whether to record requests that perform no feature evaluations under
        ``feature="none"`` and ``variant="none"``. Defaults to False.
    """

    allowed_features: frozenset[str]
    feature_variants: Mapping[str, frozenset[str]] = field(default_factory=dict)
    allowed_variants: frozenset[str] = frozenset()
    primary_feature: str | None = None
    max_features: int = 100
    max_variants_per_feature: int = 20
    max_label_length: int = 64
    max_features_per_request: int = 5
    unapproved_feature_handling: str = "drop"
    histogram_buckets: tuple[float, ...] = DEFAULT_HISTOGRAM_BUCKETS
    record_uninstrumented_requests: bool = False

    def __post_init__(self) -> None:
        # Normalize allowed_features to frozenset
        if not isinstance(self.allowed_features, frozenset):
            object.__setattr__(
                self, "allowed_features", frozenset(self.allowed_features)
            )

        if not self.allowed_features:
            raise ValueError("allowed_features must not be empty.")

        if len(self.allowed_features) > self.max_features:
            raise ValueError(
                f"allowed_features count ({len(self.allowed_features)}) "
                f"exceeds max_features limit ({self.max_features})."
            )

        for feat in self.allowed_features:
            if not isinstance(feat, str) or not feat:
                raise ValueError("Feature names must be non-empty strings.")
            if len(feat) > self.max_label_length:
                raise ValueError(
                    f"Feature name {feat!r} length ({len(feat)}) exceeds "
                    f"max_label_length ({self.max_label_length})."
                )

        if self.primary_feature is not None:
            if self.primary_feature not in self.allowed_features:
                raise ValueError(
                    f"primary_feature {self.primary_feature!r} must be in allowed_features."
                )

        # Normalize and validate feature_variants
        normalized_feature_variants: dict[str, frozenset[str]] = {}
        for feat, variants in self.feature_variants.items():
            if feat not in self.allowed_features:
                raise ValueError(
                    f"feature_variants contains feature {feat!r} which is not in allowed_features."
                )
            var_set = frozenset(variants)
            if len(var_set) > self.max_variants_per_feature:
                raise ValueError(
                    f"feature_variants for {feat!r} has {len(var_set)} variants, "
                    f"exceeding max_variants_per_feature limit ({self.max_variants_per_feature})."
                )
            for v in var_set:
                if not isinstance(v, str):
                    raise ValueError(f"Variant label {v!r} must be a string.")
                if len(v) > self.max_label_length:
                    raise ValueError(
                        f"Variant {v!r} length ({len(v)}) exceeds "
                        f"max_label_length ({self.max_label_length})."
                    )
                if v in _RESERVED_LABELS:
                    raise ValueError(
                        f"Variant label {v!r} for feature {feat!r} is a reserved label. "
                        f"Reserved labels: {sorted(_RESERVED_LABELS)}"
                    )
            normalized_feature_variants[feat] = var_set
        object.__setattr__(self, "feature_variants", normalized_feature_variants)

        # Normalize and validate allowed_variants fallback
        if not isinstance(self.allowed_variants, frozenset):
            object.__setattr__(
                self, "allowed_variants", frozenset(self.allowed_variants)
            )

        if len(self.allowed_variants) > self.max_variants_per_feature:
            raise ValueError(
                f"allowed_variants count ({len(self.allowed_variants)}) "
                f"exceeds max_variants_per_feature limit ({self.max_variants_per_feature})."
            )
        for v in self.allowed_variants:
            if not isinstance(v, str):
                raise ValueError(f"Variant label {v!r} must be a string.")
            if len(v) > self.max_label_length:
                raise ValueError(
                    f"Variant {v!r} length ({len(v)}) exceeds "
                    f"max_label_length ({self.max_label_length})."
                )
            if v in _RESERVED_LABELS:
                raise ValueError(
                    f"Variant label {v!r} is a reserved label. "
                    f"Reserved labels: {sorted(_RESERVED_LABELS)}"
                )

        if self.unapproved_feature_handling not in ("drop", "reject"):
            raise ValueError(
                f"unapproved_feature_handling must be 'drop' or 'reject', "
                f"got {self.unapproved_feature_handling!r}."
            )


class RampartMetrics:
    """Prometheus metrics collector for RAMPART feature evaluations and HTTP requests.

    Manages metric registration on an isolated or custom CollectorRegistry,
    enforces cardinality controls, and observes evaluation counts, request counts,
    and request latencies.
    """

    def __init__(
        self,
        config: RampartMetricsConfig,
        registry: CollectorRegistry | None = None,
    ) -> None:
        self.config = config
        if registry is None:
            registry = CollectorRegistry()
        self._registry = registry

        self.evaluations_total: Counter = self._get_or_create_counter(
            name="rampart_feature_evaluations_total",
            documentation="Total count of feature flag evaluations by feature, classification state, and variant.",
            labelnames=["feature", "state", "variant"],
        )

        self.http_requests_total: Counter = self._get_or_create_counter(
            name="rampart_http_requests_total",
            documentation="Total count of HTTP requests instrumented with feature flag evaluations.",
            labelnames=["feature", "variant", "outcome"],
        )

        self.http_request_duration_seconds: Histogram = self._get_or_create_histogram(
            name="rampart_http_request_duration_seconds",
            documentation="HTTP request duration in seconds for requests instrumented with feature flag evaluations.",
            labelnames=["feature", "variant", "outcome"],
            buckets=config.histogram_buckets,
        )

    def _get_or_create_counter(
        self, name: str, documentation: str, labelnames: list[str]
    ) -> Counter:
        """Register or retrieve an existing Counter from the registry."""
        collector = self._registry._names_to_collectors.get(name)
        if collector is not None:
            if isinstance(collector, Counter):
                return collector
            raise TypeError(
                f"Metric {name!r} already registered as {type(collector)!r}, expected Counter."
            )
        return Counter(
            name,
            documentation,
            labelnames=labelnames,
            registry=self._registry,
        )

    def _get_or_create_histogram(
        self,
        name: str,
        documentation: str,
        labelnames: list[str],
        buckets: tuple[float, ...],
    ) -> Histogram:
        """Register or retrieve an existing Histogram from the registry."""
        collector = self._registry._names_to_collectors.get(name)
        if collector is not None:
            if isinstance(collector, Histogram):
                return collector
            raise TypeError(
                f"Metric {name!r} already registered as {type(collector)!r}, expected Histogram."
            )
        return Histogram(
            name,
            documentation,
            labelnames=labelnames,
            buckets=buckets,
            registry=self._registry,
        )

    @property
    def registry(self) -> CollectorRegistry:
        """Return the Prometheus CollectorRegistry."""
        return self._registry

    def _resolve_variant(self, snapshot: EvaluationSnapshot) -> str:
        """Resolve a safe, bounded variant label for metric emission."""
        if snapshot.state != VariantState.ASSIGNED:
            return snapshot.variant_label

        # Check per-feature variant allowlist first
        feature_variants = self.config.feature_variants.get(snapshot.feature_name)
        if feature_variants is not None:
            if snapshot.variant_label in feature_variants:
                variant = snapshot.variant_label
            else:
                variant = "unrecognised"
        elif self.config.allowed_variants:
            if snapshot.variant_label in self.config.allowed_variants:
                variant = snapshot.variant_label
            else:
                variant = "unrecognised"
        else:
            variant = snapshot.variant_label

        if len(variant) > self.config.max_label_length:
            variant = "unrecognised"

        return variant

    def record_evaluation(self, snapshot: EvaluationSnapshot) -> bool:
        """Record a single feature evaluation.

        Parameters
        ----------
        snapshot:
            Immutable EvaluationSnapshot to record.

        Returns
        -------
        bool
            True if recorded, False if dropped due to unapproved feature.

        Raises
        ------
        ValueError
            If the feature is not approved and unapproved_feature_handling is "reject".
        """
        if snapshot.feature_name not in self.config.allowed_features:
            if self.config.unapproved_feature_handling == "reject":
                raise ValueError(
                    f"Feature {snapshot.feature_name!r} is not in the allowed_features allowlist."
                )
            logger.warning(
                "RAMPART: dropping evaluation metric for unapproved feature %r",
                snapshot.feature_name,
            )
            return False

        variant = self._resolve_variant(snapshot)
        self.evaluations_total.labels(
            feature=snapshot.feature_name,
            state=snapshot.state.value,
            variant=variant,
        ).inc()
        return True

    def record_request(
        self,
        evaluations: Sequence[EvaluationSnapshot],
        scope: Mapping[str, Any] | None,
        status_code: int | None,
        duration: float,
    ) -> None:
        """Record request-level metrics (request count, duration, evaluations).

        Parameters
        ----------
        evaluations:
            Snapshots captured during request execution.
        scope:
            ASGI scope dictionary, or None for non-ASGI contexts.
        status_code:
            HTTP response status code, or None if the request failed before headers.
        duration:
            Elapsed time of the request in seconds.
        """
        # Guard against double-counting the same request if invoked multiple times
        if scope is not None:
            state = scope.get("state")
            if isinstance(state, dict):
                if state.get("rampart_metrics_recorded"):
                    return
                state["rampart_metrics_recorded"] = True

        # 1. Record evaluation counter for all snapshots
        for snap in evaluations:
            self.record_evaluation(snap)

        # 2. Classify outcome
        outcome = classify_http_outcome(status_code)

        # 3. Deduplicate (feature, variant) pairs for allowlisted features
        seen_pairs: dict[str, str] = {}
        for snap in evaluations:
            if snap.feature_name in self.config.allowed_features:
                variant = self._resolve_variant(snap)
                # If primary_feature is specified, attribute only that feature
                if self.config.primary_feature is not None:
                    if snap.feature_name == self.config.primary_feature:
                        seen_pairs[snap.feature_name] = variant
                else:
                    if snap.feature_name not in seen_pairs:
                        if len(seen_pairs) < self.config.max_features_per_request:
                            seen_pairs[snap.feature_name] = variant

        # 4. Observe request counts and duration
        if not seen_pairs:
            if self.config.record_uninstrumented_requests:
                self.http_requests_total.labels(
                    feature="none",
                    variant="none",
                    outcome=outcome,
                ).inc()
                self.http_request_duration_seconds.labels(
                    feature="none",
                    variant="none",
                    outcome=outcome,
                ).observe(duration)
        else:
            for feat, var in seen_pairs.items():
                self.http_requests_total.labels(
                    feature=feat,
                    variant=var,
                    outcome=outcome,
                ).inc()
                self.http_request_duration_seconds.labels(
                    feature=feat,
                    variant=var,
                    outcome=outcome,
                ).observe(duration)

    def on_evaluations(
        self,
        evaluations: tuple[EvaluationSnapshot, ...],
        scope: Mapping[str, Any],
    ) -> None:
        """Callback compatible with RampartMiddleware(on_evaluations=metrics.on_evaluations)."""
        state = scope.get("state", {})
        status_code = state.get("rampart_status_code")
        duration = state.get("rampart_duration_seconds", 0.0)
        self.record_request(evaluations, scope, status_code, duration)

    def generate_latest(self) -> bytes:
        """Export metrics in Prometheus text exposition format."""
        return generate_latest(self._registry)

