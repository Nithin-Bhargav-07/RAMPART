"""Typed exceptions for Prometheus integration."""

from __future__ import annotations

from typing import Any, Optional


class PrometheusIntegrationError(Exception):
    """Base exception for all Prometheus integration errors."""

    def __init__(self, message: str, details: Optional[dict[str, Any]] = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class PrometheusSSRFError(PrometheusIntegrationError):
    """Raised when a configured Prometheus target violates SSRF policy."""


class PrometheusConnectionError(PrometheusIntegrationError):
    """Raised when connection to Prometheus server fails (network, DNS, reset)."""


class PrometheusTimeoutError(PrometheusConnectionError):
    """Raised when a request to Prometheus times out."""


class PrometheusAuthenticationError(PrometheusIntegrationError):
    """Raised when authentication credentials (HTTP Basic, Bearer) are rejected."""


class PrometheusQueryError(PrometheusIntegrationError):
    """Raised when a PromQL query is syntactically invalid or fails on server."""


class PrometheusRateLimitError(PrometheusIntegrationError):
    """Raised when Prometheus or reverse proxy returns 429 Too Many Requests."""


class PrometheusInvalidResponseError(PrometheusIntegrationError):
    """Raised when Prometheus returns a malformed or unexpected response payload."""


class PrometheusMetricMissingError(PrometheusIntegrationError):
    """Raised when a required telemetry metric is not found or has no series."""

