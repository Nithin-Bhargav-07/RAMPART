"""PromQL query building, escaping, and metric mapping definitions."""

from __future__ import annotations

import re
from typing import Dict, Optional
from pydantic import BaseModel, ConfigDict, Field


def escape_promql_label_value(val: str) -> str:
    """Escape special characters in PromQL string literal label values.

    Prevents PromQL injection when embedding feature names or variants into selectors.
    """
    # Replace \ with \\, " with \", and newlines
    escaped = val.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "\\r")
    return escaped


def build_label_selector(labels: Dict[str, str]) -> str:
    """Build a safe PromQL label selector string from a dict of label names to values."""
    pairs = []
    for k, v in sorted(labels.items()):
        if not re.match(r"^[a-zA-Z_][a-zA-Z0-9_]*$", k):
            raise ValueError(f"Invalid Prometheus label name: '{k}'")
        pairs.append(f'{k}="{escape_promql_label_value(v)}"')
    return "{" + ", ".join(pairs) + "}"


class PrometheusMetricMapping(BaseModel):
    """Mapping configuration between RAMPART domain entities and Prometheus metrics/labels."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    evaluations_metric: str = Field(default="rampart_feature_evaluations_total", max_length=128)
    http_requests_metric: str = Field(default="rampart_http_requests_total", max_length=128)
    latency_bucket_metric: str = Field(
        default="rampart_http_request_duration_seconds_bucket", max_length=128
    )
    feature_label: str = Field(default="feature", max_length=64)
    variant_label: str = Field(default="variant", max_length=64)
    outcome_label: str = Field(default="outcome", max_length=64)
    error_outcome_value: str = Field(default="http_error", max_length=64)
    success_outcome_value: str = Field(default="http_success", max_length=64)
    extra_labels: Dict[str, str] = Field(default_factory=dict)

    # Optional custom PromQL query templates (use {feature}, {variant}, {window}, etc.)
    custom_traffic_query: Optional[str] = None
    custom_error_query: Optional[str] = None
    custom_latency_p95_query: Optional[str] = None

    def build_traffic_query(
        self,
        feature_name: str,
        variant_name: str,
        window: str = "5m",
    ) -> str:
        """Construct PromQL query to calculate traffic sample count or rate over window."""
        if self.custom_traffic_query:
            return self.custom_traffic_query.format(
                feature=escape_promql_label_value(feature_name),
                variant=escape_promql_label_value(variant_name),
                window=window,
            )

        labels = {
            self.feature_label: feature_name,
            self.variant_label: variant_name,
            **self.extra_labels,
        }
        selector = build_label_selector(labels)
        # Using increase() over the window returns the total count of evaluations in the window
        return f"sum(increase({self.evaluations_metric}{selector}[{window}]))"

    def build_error_query(
        self,
        feature_name: str,
        variant_name: str,
        window: str = "5m",
    ) -> str:
        """Construct PromQL query to calculate error count over window."""
        if self.custom_error_query:
            return self.custom_error_query.format(
                feature=escape_promql_label_value(feature_name),
                variant=escape_promql_label_value(variant_name),
                window=window,
            )

        labels = {
            self.feature_label: feature_name,
            self.variant_label: variant_name,
            self.outcome_label: self.error_outcome_value,
            **self.extra_labels,
        }
        selector = build_label_selector(labels)
        # Outcome labels (http_error) are recorded on rampart_http_requests_total.
        # If http_requests_metric is configured, query it; otherwise fallback to evaluations_metric.
        metric = self.http_requests_metric or self.evaluations_metric
        return f"sum(increase({metric}{selector}[{window}]))"

    def build_latency_p95_query(
        self,
        feature_name: str,
        variant_name: str,
        window: str = "5m",
    ) -> str:
        """Construct PromQL query to calculate p95 latency in seconds."""
        if self.custom_latency_p95_query:
            return self.custom_latency_p95_query.format(
                feature=escape_promql_label_value(feature_name),
                variant=escape_promql_label_value(variant_name),
                window=window,
            )

        labels = {
            self.feature_label: feature_name,
            self.variant_label: variant_name,
            **self.extra_labels,
        }
        selector = build_label_selector(labels)
        return (
            f"histogram_quantile(0.95, sum by (le) ("
            f"rate({self.latency_bucket_metric}{selector}[{window}])))"
        )

    def build_histogram_buckets_query(
        self,
        feature_name: str,
    ) -> str:
        """Construct PromQL query to discover available histogram bucket bounds ('le')."""
        labels = {self.feature_label: feature_name, **self.extra_labels}
        selector = build_label_selector(labels)
        return f"{self.latency_bucket_metric}{selector}"

