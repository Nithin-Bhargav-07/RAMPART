"""HTTP client for Prometheus API communication with SSRF safety and retry resilience."""

from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import httpx

from app.integrations.prometheus.config import (
    PrometheusAuthType,
    PrometheusIntegrationConfig,
)
from app.integrations.prometheus.exceptions import (
    PrometheusAuthenticationError,
    PrometheusConnectionError,
    PrometheusInvalidResponseError,
    PrometheusQueryError,
    PrometheusRateLimitError,
    PrometheusTimeoutError,
)
from app.integrations.prometheus.models import (
    PrometheusConnectionTestResult,
    PrometheusQueryResult,
    PrometheusMetricSeries,
)
from app.integrations.prometheus.ssrf import validate_url_target

logger = logging.getLogger(__name__)


class PrometheusClient:
    """Robust, authenticated HTTP client for Prometheus API endpoints."""

    def __init__(
        self,
        config: PrometheusIntegrationConfig,
        custom_client: Optional[httpx.Client] = None,
    ) -> None:
        self.config = config
        # Enforce SSRF validation upfront
        validate_url_target(
            config.api_url,
            allow_private_ips=config.allow_private_ips,
            allow_insecure_http=config.allow_insecure_http,
        )

        self._custom_client = custom_client

    def _build_client(self) -> httpx.Client:
        """Create a configured httpx.Client if a custom one wasn't injected."""
        if self._custom_client is not None:
            return self._custom_client

        auth = None
        headers: Dict[str, str] = {
            "Accept": "application/json",
            "User-Agent": "RAMPART-Prometheus-Adapter/1.0",
        }

        if self.config.auth_type == PrometheusAuthType.BASIC:
            if self.config.username and self.config.password:
                auth = httpx.BasicAuth(self.config.username, self.config.password)
        elif self.config.auth_type == PrometheusAuthType.BEARER:
            if self.config.bearer_token:
                headers["Authorization"] = f"Bearer {self.config.bearer_token}"

        return httpx.Client(
            base_url=self.config.api_url,
            auth=auth,
            headers=headers,
            timeout=self.config.timeout_seconds,
            verify=self.config.verify_tls,
        )

    def _request_with_retry(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Execute an HTTP request with retry logic on transient network or 5xx errors."""
        client = self._build_client()
        attempts = 0
        max_attempts = self.config.max_retries + 1
        backoff_seconds = 0.5

        try:
            while attempts < max_attempts:
                attempts += 1
                try:
                    response = client.request(method, path, params=params)

                    # Check for rate limiting
                    if response.status_code == 429:
                        raise PrometheusRateLimitError(
                            "Prometheus rate limit exceeded (HTTP 429).",
                            details={"status_code": 429, "path": path},
                        )

                    # Check for authentication failures (do not retry)
                    if response.status_code in (401, 403):
                        raise PrometheusAuthenticationError(
                            f"Prometheus authentication failed with HTTP {response.status_code}.",
                            details={"status_code": response.status_code, "path": path},
                        )

                    # Check for client query errors (do not retry)
                    if response.status_code == 400:
                        try:
                            err_data = response.json()
                            msg = err_data.get("error", response.text)
                        except Exception:
                            msg = response.text
                        raise PrometheusQueryError(
                            f"Prometheus query syntax/execution error: {msg}",
                            details={"status_code": 400, "error": msg},
                        )

                    # Check for transient server errors (retry)
                    if response.status_code in (502, 503, 504):
                        if attempts < max_attempts:
                            time.sleep(backoff_seconds)
                            backoff_seconds *= 2
                            continue
                        raise PrometheusConnectionError(
                            f"Prometheus server unavailable with HTTP {response.status_code}.",
                            details={"status_code": response.status_code, "path": path},
                        )

                    response.raise_for_status()

                    # Parse JSON
                    try:
                        data = response.json()
                    except Exception as exc:
                        raise PrometheusInvalidResponseError(
                            f"Failed to parse JSON response from Prometheus: {exc}",
                            details={"raw_response": response.text[:500]},
                        ) from exc

                    if not isinstance(data, dict):
                        raise PrometheusInvalidResponseError(
                            "Unexpected non-dictionary root in Prometheus response.",
                            details={"type": type(data).__name__},
                        )

                    if data.get("status") != "success":
                        err_msg = data.get("error", "Unknown Prometheus error")
                        raise PrometheusQueryError(
                            f"Prometheus returned error status: {err_msg}",
                            details=data,
                        )

                    return data

                except (httpx.TimeoutException, httpx.ConnectTimeout) as exc:
                    if attempts < max_attempts:
                        time.sleep(backoff_seconds)
                        backoff_seconds *= 2
                        continue
                    raise PrometheusTimeoutError(
                        f"Connection to Prometheus timed out: {exc}",
                        details={"path": path},
                    ) from exc

                except (httpx.ConnectError, httpx.NetworkError) as exc:
                    if attempts < max_attempts:
                        time.sleep(backoff_seconds)
                        backoff_seconds *= 2
                        continue
                    raise PrometheusConnectionError(
                        f"Failed to connect to Prometheus: {exc}",
                        details={"path": path},
                    ) from exc

        finally:
            if self._custom_client is None:
                client.close()

        raise PrometheusConnectionError(f"Request failed after {max_attempts} attempts.")

    def query(
        self,
        query_expr: str,
        time_point: Optional[datetime | float] = None,
    ) -> PrometheusQueryResult:
        """Execute an instant PromQL query via GET /api/v1/query.

        Parameters
        ----------
        query_expr:
            The PromQL query expression.
        time_point:
            Optional evaluation timestamp.

        Returns
        -------
        PrometheusQueryResult
        """
        params: Dict[str, Any] = {"query": query_expr}
        if time_point is not None:
            if isinstance(time_point, datetime):
                params["time"] = time_point.timestamp()
            else:
                params["time"] = float(time_point)

        data = self._request_with_retry("GET", "/api/v1/query", params=params)
        res_data = data.get("data", {})
        result_type = res_data.get("resultType", "vector")
        raw_results = res_data.get("result", [])

        series_list: List[PrometheusMetricSeries] = []

        if result_type == "vector":
            for item in raw_results:
                metric = item.get("metric", {})
                val_tuple = item.get("value", [None, None])
                ts = None
                val = None
                if len(val_tuple) == 2:
                    try:
                        ts = datetime.fromtimestamp(float(val_tuple[0]), tz=timezone.utc)
                    except (ValueError, TypeError):
                        pass
                    try:
                        val = float(val_tuple[1])
                    except (ValueError, TypeError):
                        pass
                series_list.append(PrometheusMetricSeries(metric=metric, value=val, timestamp=ts))

        elif result_type == "matrix":
            for item in raw_results:
                metric = item.get("metric", {})
                values = item.get("values", [])
                latest_ts = None
                latest_val = None
                if values:
                    # Pick newest sample in range
                    latest_tuple = values[-1]
                    try:
                        latest_ts = datetime.fromtimestamp(float(latest_tuple[0]), tz=timezone.utc)
                    except (ValueError, TypeError):
                        pass
                    try:
                        latest_val = float(latest_tuple[1])
                    except (ValueError, TypeError):
                        pass
                series_list.append(
                    PrometheusMetricSeries(metric=metric, value=latest_val, timestamp=latest_ts)
                )

        elif result_type == "scalar":
            # [timestamp, "value"]
            val_tuple = res_data.get("result", [None, None])
            ts = None
            val = None
            if len(val_tuple) == 2:
                try:
                    ts = datetime.fromtimestamp(float(val_tuple[0]), tz=timezone.utc)
                    val = float(val_tuple[1])
                except (ValueError, TypeError):
                    pass
            series_list.append(PrometheusMetricSeries(metric={}, value=val, timestamp=ts))

        return PrometheusQueryResult(
            result_type=result_type,
            series=series_list,
            raw_status="success",
            is_empty=len(series_list) == 0,
        )

    def query_range(
        self,
        query_expr: str,
        start: datetime | float,
        end: datetime | float,
        step: str | int | float = "15s",
    ) -> PrometheusQueryResult:
        """Execute a range PromQL query via GET /api/v1/query_range."""
        params: Dict[str, Any] = {
            "query": query_expr,
            "start": start.timestamp() if isinstance(start, datetime) else float(start),
            "end": end.timestamp() if isinstance(end, datetime) else float(end),
            "step": step,
        }
        data = self._request_with_retry("GET", "/api/v1/query_range", params=params)
        res_data = data.get("data", {})
        result_type = res_data.get("resultType", "matrix")
        raw_results = res_data.get("result", [])

        series_list: List[PrometheusMetricSeries] = []
        for item in raw_results:
            metric = item.get("metric", {})
            values = item.get("values", [])
            latest_ts = None
            latest_val = None
            if values:
                latest_tuple = values[-1]
                try:
                    latest_ts = datetime.fromtimestamp(float(latest_tuple[0]), tz=timezone.utc)
                    latest_val = float(latest_tuple[1])
                except (ValueError, TypeError):
                    pass
            series_list.append(
                PrometheusMetricSeries(metric=metric, value=latest_val, timestamp=latest_ts)
            )

        return PrometheusQueryResult(
            result_type=result_type,
            series=series_list,
            raw_status="success",
            is_empty=len(series_list) == 0,
        )

    def get_label_values(self, label_name: str) -> List[str]:
        """Fetch all known values for a given label via GET /api/v1/label/{label_name}/values."""
        data = self._request_with_retry("GET", f"/api/v1/label/{label_name}/values")
        values = data.get("data", [])
        return [str(v) for v in values if isinstance(v, (str, int, float))]

    def get_metric_names(self) -> List[str]:
        """Fetch all active metric names via GET /api/v1/label/__name__/values."""
        return self.get_label_values("__name__")

    def get_metadata(self, metric: Optional[str] = None) -> Dict[str, Any]:
        """Fetch metric metadata via GET /api/v1/metadata."""
        params = {"metric": metric} if metric else None
        data = self._request_with_retry("GET", "/api/v1/metadata", params=params)
        return data.get("data", {})

    def test_connection(self) -> PrometheusConnectionTestResult:
        """Verify Prometheus connectivity, credentials, and query execution."""
        # Stage 1: Basic reachability & query execution
        try:
            res = self.query("1")
            if not res.series or res.series[0].value != 1.0:
                return PrometheusConnectionTestResult(
                    success=False,
                    stage="QUERY_EXECUTION",
                    error_type="UnexpectedQueryResult",
                    message="Prometheus query test returned unexpected result.",
                    details={"series_count": len(res.series)},
                )
        except PrometheusAuthenticationError as exc:
            return PrometheusConnectionTestResult(
                success=False,
                stage="AUTHENTICATION",
                error_type="AuthenticationError",
                message=exc.message,
                details=exc.details,
            )
        except (PrometheusConnectionError, PrometheusTimeoutError) as exc:
            return PrometheusConnectionTestResult(
                success=False,
                stage="CONNECTIVITY",
                error_type="ConnectionError",
                message=exc.message,
                details=exc.details,
            )
        except Exception as exc:
            return PrometheusConnectionTestResult(
                success=False,
                stage="QUERY_EXECUTION",
                error_type=type(exc).__name__,
                message=str(exc),
            )

        # Stage 2: Metadata / label query check
        labels_count = 0
        try:
            metric_names = self.get_metric_names()
            labels_count = len(metric_names)
        except Exception:
            # Metadata query is optional for test success if instant query succeeded
            pass

        return PrometheusConnectionTestResult(
            success=True,
            stage="COMPLETE",
            message="Successfully connected to Prometheus server and executed query.",
            details={"available_metrics_count": labels_count},
        )

