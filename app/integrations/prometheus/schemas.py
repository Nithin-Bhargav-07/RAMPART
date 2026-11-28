"""Pydantic request and response schemas for Prometheus integration API."""

from __future__ import annotations

from typing import Any, Dict, Optional
from pydantic import BaseModel, ConfigDict, Field

from app.integrations.prometheus.config import PrometheusAuthType
from app.utils.datetimes import UtcDateTime


class PrometheusConnectRequest(BaseModel):
    """Request payload to configure and persist Prometheus integration."""

    model_config = ConfigDict(extra="forbid")

    api_url: str = Field(..., min_length=1, max_length=512)
    auth_type: PrometheusAuthType = Field(default=PrometheusAuthType.NONE)
    username: Optional[str] = Field(default=None, max_length=128)
    password: Optional[str] = Field(default=None, max_length=256)
    bearer_token: Optional[str] = Field(default=None, max_length=1024)
    verify_tls: bool = Field(default=True)


class PrometheusStatusResponse(BaseModel):
    """Safe status view of Prometheus integration without credentials."""

    model_config = ConfigDict(from_attributes=True)

    is_configured: bool
    status: str
    api_url: Optional[str] = None
    auth_type: Optional[str] = None
    verify_tls: bool = True
    metric_mappings: Dict[str, Any] = Field(default_factory=dict)
    last_connection_test_at: Optional[UtcDateTime] = None
    last_connection_test_success: Optional[bool] = None
    last_connection_test_error: Optional[str] = None
    last_successful_connection_at: Optional[UtcDateTime] = None


class PrometheusTestResponse(BaseModel):
    """Result of testing Prometheus connection."""

    success: bool
    stage: str
    error_type: Optional[str] = None
    error_message: Optional[str] = None
    tested_at: UtcDateTime
    details: Dict[str, Any] = Field(default_factory=dict)


class PrometheusMetricMappingsRequest(BaseModel):
    """Update metric and label mappings."""

    model_config = ConfigDict(extra="forbid")

    evaluations_metric: Optional[str] = Field(default="rampart_feature_evaluations_total", max_length=128)
    http_requests_metric: Optional[str] = Field(default="rampart_http_requests_total", max_length=128)
    latency_bucket_metric: Optional[str] = Field(
        default="rampart_http_request_duration_seconds_bucket", max_length=128
    )
    feature_label: Optional[str] = Field(default="feature", max_length=64)
    variant_label: Optional[str] = Field(default="variant", max_length=64)
    outcome_label: Optional[str] = Field(default="outcome", max_length=64)
    error_outcome_value: Optional[str] = Field(default="http_error", max_length=64)
    success_outcome_value: Optional[str] = Field(default="http_success", max_length=64)
    extra_labels: Dict[str, str] = Field(default_factory=dict)
    custom_traffic_query: Optional[str] = None
    custom_error_query: Optional[str] = None
    custom_latency_p95_query: Optional[str] = None

