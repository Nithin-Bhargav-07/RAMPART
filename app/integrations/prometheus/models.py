"""Data models and connection test results for Prometheus integration."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class PrometheusConnectionTestResult(BaseModel):
    """Structured result of a Prometheus connection test."""

    model_config = ConfigDict(frozen=True)

    success: bool
    stage: str  # CONNECTIVITY, AUTHENTICATION, QUERY_EXECUTION, COMPLETE
    error_type: Optional[str] = None
    message: str
    details: Dict[str, Any] = Field(default_factory=dict)


class PrometheusMetricSeries(BaseModel):
    """Single Prometheus time series with metric labels and sample value."""

    model_config = ConfigDict(frozen=True)

    metric: Dict[str, str] = Field(default_factory=dict)
    value: Optional[float] = None
    timestamp: Optional[datetime] = None


class PrometheusQueryResult(BaseModel):
    """Structured, parsed Prometheus instant or range query result."""

    model_config = ConfigDict(frozen=True)

    result_type: str  # "vector", "matrix", "scalar", "string"
    series: List[PrometheusMetricSeries] = Field(default_factory=list)
    raw_status: str = "success"
    is_empty: bool = False

