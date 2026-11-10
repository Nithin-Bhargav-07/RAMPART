"""Prometheus telemetry integration for RAMPART."""

from app.integrations.prometheus.client import PrometheusClient
from app.integrations.prometheus.config import (
    PrometheusAuthType,
    PrometheusIntegrationConfig,
)
from app.integrations.prometheus.exceptions import (
    PrometheusAuthenticationError,
    PrometheusConnectionError,
    PrometheusIntegrationError,
    PrometheusQueryError,
    PrometheusSSRFError,
    PrometheusTimeoutError,
)
from app.integrations.prometheus.histogram import (
    HistogramSuitabilityResult,
    inspect_histogram_bucket_suitability,
)
from app.integrations.prometheus.models import (
    PrometheusConnectionTestResult,
    PrometheusQueryResult,
)
from app.integrations.prometheus.normalizer import PrometheusNormalizer
from app.integrations.prometheus.query import (
    PrometheusMetricMapping,
    escape_promql_label_value,
)

__all__ = [
    "PrometheusClient",
    "PrometheusAuthType",
    "PrometheusIntegrationConfig",
    "PrometheusIntegrationError",
    "PrometheusSSRFError",
    "PrometheusConnectionError",
    "PrometheusTimeoutError",
    "PrometheusAuthenticationError",
    "PrometheusQueryError",
    "HistogramSuitabilityResult",
    "inspect_histogram_bucket_suitability",
    "PrometheusConnectionTestResult",
    "PrometheusQueryResult",
    "PrometheusNormalizer",
    "PrometheusMetricMapping",
    "escape_promql_label_value",
]

