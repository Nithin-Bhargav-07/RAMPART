"""Unit tests for the Prometheus integration adapter."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import httpx
import pytest

from app.integrations.prometheus.client import PrometheusClient
from app.integrations.prometheus.config import (
    PrometheusIntegrationConfig,
)
from app.integrations.prometheus.exceptions import (
    PrometheusAuthenticationError,
    PrometheusQueryError,
    PrometheusRateLimitError,
    PrometheusSSRFError,
)
from app.integrations.prometheus.histogram import (
    inspect_histogram_bucket_suitability,
)
from app.integrations.prometheus.normalizer import PrometheusNormalizer
from app.integrations.prometheus.query import (
    PrometheusMetricMapping,
    build_label_selector,
    escape_promql_label_value,
)
from app.integrations.prometheus.ssrf import validate_url_target
from rampart.gate.models import RolloutConfig, VariantAllocation


# ── SSRF & Target Validation Tests ───────────────────────────────────────────

class TestPrometheusSSRFValidation:
    def test_localhost_blocked_by_default(self) -> None:
        with pytest.raises(PrometheusSSRFError):
            validate_url_target("https://localhost:9090")

    def test_private_ip_blocked_by_default(self) -> None:
        with pytest.raises(PrometheusSSRFError):
            validate_url_target("https://192.168.1.100:9090")

    def test_cloud_metadata_ip_blocked(self) -> None:
        with pytest.raises(PrometheusSSRFError):
            validate_url_target("https://169.254.169.254/latest/meta-data/")

    def test_insecure_http_rejected_by_default(self) -> None:
        with pytest.raises(PrometheusSSRFError):
            validate_url_target("http://prometheus.example.com")

    def test_insecure_http_allowed_when_flag_set(self, monkeypatch) -> None:
        import socket
        # Mock DNS resolution to public IP
        monkeypatch.setattr(socket, "getaddrinfo", lambda host, port: [(None, None, None, None, ("93.184.216.34", 80))])
        validate_url_target(
            "http://prometheus.example.com",
            allow_insecure_http=True,
        )

    def test_private_ip_allowed_when_flag_set(self) -> None:
        # Should not raise
        validate_url_target(
            "http://127.0.0.1:9090",
            allow_private_ips=True,
            allow_insecure_http=True,
        )


# ── PromQL Query Builder & Injection Prevention Tests ─────────────────────────

class TestPromQLQueryBuilder:
    def test_promql_escaping_prevents_injection(self) -> None:
        malicious_input = 'my_flag", variant="injected'
        escaped = escape_promql_label_value(malicious_input)
        assert '\\"' in escaped
        assert escaped == 'my_flag\\", variant=\\"injected'

    def test_build_label_selector(self) -> None:
        labels = {"feature": "dark_mode", "variant": 'special"quote'}
        selector = build_label_selector(labels)
        assert selector == '{feature="dark_mode", variant="special\\"quote"}'

    def test_invalid_label_name_rejected(self) -> None:
        with pytest.raises(ValueError):
            build_label_selector({"invalid-label-name": "value"})

    def test_default_queries_construction(self) -> None:
        mapping = PrometheusMetricMapping()
        q_traffic = mapping.build_traffic_query("checkout", "treatment", "5m")
        assert "rampart_feature_evaluations_total" in q_traffic
        assert 'feature="checkout"' in q_traffic
        assert 'variant="treatment"' in q_traffic
        assert "[5m]" in q_traffic

        # Aligned to actual RAMPART instrumentation (rampart_http_requests_total, http_error)
        q_err = mapping.build_error_query("checkout", "treatment", "5m")
        assert "rampart_http_requests_total" in q_err
        assert 'outcome="http_error"' in q_err

        # Aligned to actual RAMPART instrumentation (rampart_http_request_duration_seconds_bucket)
        q_lat = mapping.build_latency_p95_query("checkout", "treatment", "5m")
        assert "histogram_quantile(0.95" in q_lat
        assert "rampart_http_request_duration_seconds_bucket" in q_lat

    def test_custom_queries_and_backwards_compatibility(self) -> None:
        custom_mapping = PrometheusMetricMapping(
            evaluations_metric="custom_eval_total",
            http_requests_metric="custom_http_total",
            latency_bucket_metric="rampart_feature_evaluation_duration_seconds_bucket",
            error_outcome_value="error",
        )
        q_err = custom_mapping.build_error_query("checkout", "treatment", "5m")
        assert "custom_http_total" in q_err
        assert 'outcome="error"' in q_err

        q_lat = custom_mapping.build_latency_p95_query("checkout", "treatment", "5m")
        assert "rampart_feature_evaluation_duration_seconds_bucket" in q_lat


# ── Histogram Bucket Suitability Tests ────────────────────────────────────────

class TestHistogramBucketSuitability:
    def test_suitable_buckets_near_threshold(self) -> None:
        # Standard Prometheus duration buckets in seconds
        buckets = [0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, "+Inf"]
        # Threshold: 250ms (0.25s)
        res = inspect_histogram_bucket_suitability(buckets, threshold_ms=250.0)
        assert res.is_suitable is True
        assert res.error_message is None
        assert res.surrounding_bucket_upper == 0.25
        assert len(res.warnings) == 0

    def test_threshold_exceeds_max_finite_bucket(self) -> None:
        buckets = [0.01, 0.05, 0.1, 0.5, "+Inf"]  # max is 0.5s = 500ms
        res = inspect_histogram_bucket_suitability(buckets, threshold_ms=1000.0)
        assert res.is_suitable is False
        assert "exceeds the maximum finite histogram bucket" in res.error_message

    def test_threshold_below_min_bucket_issues_warning(self) -> None:
        buckets = [0.1, 0.5, 1.0, 2.0]  # min is 100ms
        res = inspect_histogram_bucket_suitability(buckets, threshold_ms=20.0)
        assert res.is_suitable is True
        assert any("below the smallest histogram bucket" in w for w in res.warnings)

    def test_coarse_bucket_gap_issues_warning(self) -> None:
        # Buckets: 0.1s (100ms) and 1.0s (1000ms), threshold 150ms -> gap is 900ms / 150ms = 600%
        buckets = [0.1, 1.0]
        res = inspect_histogram_bucket_suitability(
            buckets, threshold_ms=150.0, max_relative_gap=1.0
        )
        assert res.is_suitable is True
        assert any("resolution near threshold is coarse" in w for w in res.warnings)


# ── Prometheus Client Tests (Mocked HTTP) ─────────────────────────────────────

class TestPrometheusClientMocked:
    @pytest.fixture
    def mock_client_factory(self):
        def _factory(handler):
            transport = httpx.MockTransport(handler)
            http_client = httpx.Client(transport=transport, base_url="http://prometheus.local")
            cfg = PrometheusIntegrationConfig(
                api_url="http://prometheus.local",
                allow_private_ips=True,
                allow_insecure_http=True,
            )
            return PrometheusClient(config=cfg, custom_client=http_client)
        return _factory

    def test_instant_query_vector_success(self, mock_client_factory) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            assert request.url.path == "/api/v1/query"
            data = {
                "status": "success",
                "data": {
                    "resultType": "vector",
                    "result": [
                        {
                            "metric": {"feature": "login", "variant": "treatment"},
                            "value": [1700000000.0, "42.5"],
                        }
                    ],
                },
            }
            return httpx.Response(200, json=data)

        client = mock_client_factory(handler)
        res = client.query("rampart_feature_evaluations_total")
        assert res.result_type == "vector"
        assert len(res.series) == 1
        assert res.series[0].value == 42.5
        assert res.series[0].metric["feature"] == "login"

    def test_query_empty_vector(self, mock_client_factory) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            data = {
                "status": "success",
                "data": {"resultType": "vector", "result": []},
            }
            return httpx.Response(200, json=data)

        client = mock_client_factory(handler)
        res = client.query("non_existent_metric")
        assert res.is_empty is True
        assert len(res.series) == 0

    def test_query_syntax_error_returns_prometheus_query_error(self, mock_client_factory) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(400, json={"status": "error", "error": "parse error at char 5"})

        client = mock_client_factory(handler)
        with pytest.raises(PrometheusQueryError) as exc_info:
            client.query("invalid promql query {{")
        assert "parse error" in str(exc_info.value)

    def test_auth_error_returns_authentication_error(self, mock_client_factory) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(401, json={"status": "error", "error": "unauthorized"})

        client = mock_client_factory(handler)
        with pytest.raises(PrometheusAuthenticationError):
            client.query("up")

    def test_rate_limit_error(self, mock_client_factory) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(429, text="Too Many Requests")

        client = mock_client_factory(handler)
        with pytest.raises(PrometheusRateLimitError):
            client.query("up")

    def test_connection_test_success(self, mock_client_factory) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/api/v1/query":
                data = {
                    "status": "success",
                    "data": {
                        "resultType": "vector",
                        "result": [{"metric": {}, "value": [1700000000.0, "1"]}],
                    },
                }
                return httpx.Response(200, json=data)
            elif request.url.path == "/api/v1/label/__name__/values":
                data = {"status": "success", "data": ["metric_a", "metric_b"]}
                return httpx.Response(200, json=data)
            return httpx.Response(404)

        client = mock_client_factory(handler)
        test_res = client.test_connection()
        assert test_res.success is True
        assert test_res.stage == "COMPLETE"
        assert test_res.details["available_metrics_count"] == 2


# ── Observation Normalization Tests ──────────────────────────────────────────

class TestObservationNormalizer:
    @pytest.fixture
    def rollout_config(self) -> RolloutConfig:
        return RolloutConfig(
            feature_name="checkout_flow",
            environment="production",
            experiment_id="exp-101",
            control_variant="control",
            treatment_variants=["treatment"],
            variant_allocations=[
                VariantAllocation(variant="control", percentage=50.0),
                VariantAllocation(variant="treatment", percentage=50.0),
            ],
        )

    def test_normalizer_healthy_traffic_and_zero_errors(self, rollout_config) -> None:
        now = datetime.now(timezone.utc)
        def handler(request: httpx.Request) -> httpx.Response:
            q = request.url.params.get("query", "")
            ts = now.timestamp()
            if "rampart_feature_evaluations_total" in q:
                if 'outcome="error"' in q:
                    # Empty error vector -> 0 errors
                    return httpx.Response(200, json={"status": "success", "data": {"resultType": "vector", "result": []}})
                else:
                    # 500 samples
                    return httpx.Response(200, json={"status": "success", "data": {"resultType": "vector", "result": [{"metric": {}, "value": [ts, "500"]}]}})
            elif "duration_seconds_bucket" in q:
                # 0.045s = 45ms latency
                return httpx.Response(200, json={"status": "success", "data": {"resultType": "vector", "result": [{"metric": {}, "value": [ts, "0.045"]}]}})
            return httpx.Response(200, json={"status": "success", "data": {"resultType": "vector", "result": []}})

        transport = httpx.MockTransport(handler)
        http_client = httpx.Client(transport=transport, base_url="http://prometheus.local")
        cfg = PrometheusIntegrationConfig(
            api_url="http://prometheus.local",
            allow_private_ips=True,
            allow_insecure_http=True,
        )
        client = PrometheusClient(config=cfg, custom_client=http_client)
        normalizer = PrometheusNormalizer(client=client)

        obs = normalizer.collect_observation(
            rollout=rollout_config,
            window_start=now - timedelta(minutes=5),
            window_end=now,
            evaluated_at=now,
        )

        assert obs.feature_name == "checkout_flow"
        assert obs.control_sample_count == 500
        assert obs.treatment_sample_count == 500
        assert obs.control_error_count == 0
        assert obs.treatment_error_count == 0
        assert obs.control_error_rate == 0.0
        assert obs.treatment_error_rate == 0.0
        assert obs.control_p95_latency_ms == pytest.approx(45.0)
        assert obs.treatment_p95_latency_ms == pytest.approx(45.0)
        assert obs.data_freshness_seconds is not None

    def test_normalizer_empty_traffic_yields_zero_samples_and_none_errors(self, rollout_config) -> None:
        """When Prometheus has no traffic samples, errors and latencies must remain None."""
        now = datetime.now(timezone.utc)
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, json={"status": "success", "data": {"resultType": "vector", "result": []}})

        transport = httpx.MockTransport(handler)
        http_client = httpx.Client(transport=transport, base_url="http://prometheus.local")
        cfg = PrometheusIntegrationConfig(
            api_url="http://prometheus.local",
            allow_private_ips=True,
            allow_insecure_http=True,
        )
        client = PrometheusClient(config=cfg, custom_client=http_client)
        normalizer = PrometheusNormalizer(client=client)

        obs = normalizer.collect_observation(
            rollout=rollout_config,
            window_start=now - timedelta(minutes=5),
            window_end=now,
            evaluated_at=now,
        )

        assert obs.control_sample_count == 0
        assert obs.treatment_sample_count == 0
        assert obs.control_error_count is None
        assert obs.treatment_error_count is None
        assert obs.control_error_rate is None
        assert obs.treatment_error_rate is None
        assert obs.control_p95_latency_ms is None
        assert obs.treatment_p95_latency_ms is None
