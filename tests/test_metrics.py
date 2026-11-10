"""Tests for RAMPART Prometheus Metrics Integration (Component 2 — Stage 2).

Covers:
- Configuration validation and cardinality constraints.
- Custom and multiple CollectorRegistry handling without duplicate series errors.
- Feature evaluation counter increments and classification states.
- HTTP request counter and duration histogram observations.
- HTTP outcome classification (http_success, http_error).
- Allowlist enforcement for features and variants.
- Unknown and overlong variant mapping to 'unrecognised'.
- Safe handling and rejection modes for unapproved features.
- Request deduplication (preventing multiple counts per request).
- Primary feature attribution.
- Full FastAPI/Starlette middleware integration (sync, async, error, cancel, stream).
- PII and credential non-exposure in Prometheus exposition format.
"""

from __future__ import annotations

import asyncio
from typing import Any
from unittest.mock import MagicMock

import pytest
from fastapi import FastAPI, Response
from prometheus_client import CollectorRegistry, CONTENT_TYPE_LATEST
from starlette.responses import StreamingResponse
from starlette.testclient import TestClient

from rampart.exceptions import RampartEvaluationError
from rampart.metrics import (
    OUTCOME_HTTP_ERROR,
    OUTCOME_HTTP_SUCCESS,
    RampartMetrics,
    RampartMetricsConfig,
    classify_http_outcome,
)
from rampart.middleware import RampartMiddleware
from rampart.snapshot import EvaluationSnapshot, VariantState
from rampart.wrapper import clear_evaluations, evaluate
from tests.helpers import (
    ALLOWED_VARIANTS,
    FEATURE_NAME,
    IDENTITY,
    make_flag,
)
from tests.test_security import (
    _FAKE_API_TOKEN,
    _FAKE_API_URL,
    _FAKE_IDENTITY_EMAIL,
    _client_raising_pii_sdk_error,
)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_client_with_flag(variant: str | None = "treatment_a", enabled: bool = True) -> MagicMock:
    """Mock Flagsmith client returning a Flag with the requested variant."""
    client = MagicMock()
    flags_mock = MagicMock()
    flags_mock.get_flag.return_value = make_flag(enabled=enabled, variant=variant)
    client.get_identity_flags.return_value = flags_mock
    return client


def _make_snapshot(
    feature_name: str = FEATURE_NAME,
    state: VariantState = VariantState.ASSIGNED,
    variant_label: str = "treatment_a",
    enabled: bool = True,
) -> EvaluationSnapshot:
    return EvaluationSnapshot(
        feature_name=feature_name,
        state=state,
        variant_label=variant_label,
        enabled=enabled,
        experiment_id="42",
        is_default=False,
        evaluation_source="remote",
    )


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture(autouse=True)
def reset_eval_context() -> None:
    clear_evaluations()
    yield
    clear_evaluations()


# ── 1. Configuration & Cardinality Limit Tests ────────────────────────────────

class TestMetricsConfig:
    """Validation of RampartMetricsConfig and cardinality limits."""

    def test_valid_config(self) -> None:
        cfg = RampartMetricsConfig(
            allowed_features=frozenset({"checkout", "search"}),
            feature_variants={"checkout": frozenset({"v1", "v2"})},
        )
        assert "checkout" in cfg.allowed_features
        assert "search" in cfg.allowed_features
        assert cfg.feature_variants["checkout"] == frozenset({"v1", "v2"})

    def test_empty_allowed_features_rejected(self) -> None:
        with pytest.raises(ValueError, match="allowed_features must not be empty"):
            RampartMetricsConfig(allowed_features=frozenset())

    def test_max_features_limit_enforced(self) -> None:
        features = frozenset({f"feat_{i}" for i in range(10)})
        with pytest.raises(ValueError, match="exceeds max_features limit"):
            RampartMetricsConfig(allowed_features=features, max_features=5)

    def test_feature_name_length_limit_enforced(self) -> None:
        long_feat = "a" * 65
        with pytest.raises(ValueError, match="exceeds max_label_length"):
            RampartMetricsConfig(allowed_features=frozenset({long_feat}), max_label_length=64)

    def test_unapproved_feature_in_feature_variants_rejected(self) -> None:
        with pytest.raises(ValueError, match="not in allowed_features"):
            RampartMetricsConfig(
                allowed_features=frozenset({"feature_a"}),
                feature_variants={"feature_b": frozenset({"v1"})},
            )

    def test_max_variants_limit_enforced(self) -> None:
        variants = frozenset({f"var_{i}" for i in range(10)})
        with pytest.raises(ValueError, match="exceeding max_variants_per_feature"):
            RampartMetricsConfig(
                allowed_features=frozenset({"feat"}),
                feature_variants={"feat": variants},
                max_variants_per_feature=5,
            )

    def test_variant_label_length_limit_enforced(self) -> None:
        long_variant = "v" * 65
        with pytest.raises(ValueError, match="exceeds max_label_length"):
            RampartMetricsConfig(
                allowed_features=frozenset({"feat"}),
                feature_variants={"feat": frozenset({long_variant})},
                max_label_length=64,
            )

    def test_reserved_label_in_variants_rejected(self) -> None:
        for reserved in ("disabled", "default", "not_reported", "unrecognised"):
            with pytest.raises(ValueError, match="reserved label"):
                RampartMetricsConfig(
                    allowed_features=frozenset({"feat"}),
                    feature_variants={"feat": frozenset({reserved, "valid_v"})},
                )

    def test_invalid_unapproved_feature_handling_rejected(self) -> None:
        with pytest.raises(ValueError, match="unapproved_feature_handling"):
            RampartMetricsConfig(
                allowed_features=frozenset({"feat"}),
                unapproved_feature_handling="invalid_mode",  # type: ignore[arg-type]
            )

    def test_primary_feature_must_be_in_allowed_features(self) -> None:
        with pytest.raises(ValueError, match="primary_feature.*must be in allowed_features"):
            RampartMetricsConfig(
                allowed_features=frozenset({"feat_a"}),
                primary_feature="feat_b",
            )


# ── 2. CollectorRegistry & Duplicate Registration Tests ───────────────────────

class TestPrometheusRegistration:
    """Registry isolation and duplicate prevention."""

    def test_isolated_custom_registry(self) -> None:
        reg1 = CollectorRegistry()
        reg2 = CollectorRegistry()

        cfg = RampartMetricsConfig(allowed_features=frozenset({"feat_a"}))
        m1 = RampartMetrics(cfg, registry=reg1)
        m2 = RampartMetrics(cfg, registry=reg2)

        m1.record_evaluation(_make_snapshot(feature_name="feat_a"))
        assert b'rampart_feature_evaluations_total{feature="feat_a"' in m1.generate_latest()
        # reg2 should not contain evaluations for m1
        assert b'rampart_feature_evaluations_total{feature="feat_a"' not in m2.generate_latest()

    def test_multiple_instances_on_same_registry_do_not_raise(self) -> None:
        reg = CollectorRegistry()
        cfg = RampartMetricsConfig(allowed_features=frozenset({"feat_a"}))
        m1 = RampartMetrics(cfg, registry=reg)
        # Creating a second instance with the same registry should reuse collectors
        m2 = RampartMetrics(cfg, registry=reg)
        assert m1.evaluations_total is m2.evaluations_total
        assert m1.http_requests_total is m2.http_requests_total
        assert m1.http_request_duration_seconds is m2.http_request_duration_seconds

    def test_generate_latest_output_format(self) -> None:
        reg = CollectorRegistry()
        cfg = RampartMetricsConfig(allowed_features=frozenset({"checkout"}))
        m = RampartMetrics(cfg, registry=reg)
        m.record_evaluation(_make_snapshot(feature_name="checkout", variant_label="v1"))
        output = m.generate_latest().decode("utf-8")
        assert "# HELP rampart_feature_evaluations_total" in output
        assert "# TYPE rampart_feature_evaluations_total counter" in output
        assert 'rampart_feature_evaluations_total{feature="checkout",state="assigned",variant="v1"} 1.0' in output


# ── 3. Evaluation Metrics & Cardinality Enforcement ───────────────────────────

class TestEvaluationMetrics:
    """Evaluation counter increments and variant bounding."""

    def test_evaluation_counter_increments_for_all_states(self) -> None:
        reg = CollectorRegistry()
        cfg = RampartMetricsConfig(allowed_features=frozenset({"feat"}))
        m = RampartMetrics(cfg, registry=reg)

        m.record_evaluation(_make_snapshot(feature_name="feat", state=VariantState.ASSIGNED, variant_label="v1"))
        m.record_evaluation(_make_snapshot(feature_name="feat", state=VariantState.DISABLED, variant_label="disabled"))
        m.record_evaluation(_make_snapshot(feature_name="feat", state=VariantState.DEFAULT, variant_label="default"))
        m.record_evaluation(_make_snapshot(feature_name="feat", state=VariantState.NOT_REPORTED, variant_label="not_reported"))

        out = m.generate_latest().decode("utf-8")
        assert 'rampart_feature_evaluations_total{feature="feat",state="assigned",variant="v1"} 1.0' in out
        assert 'rampart_feature_evaluations_total{feature="feat",state="disabled",variant="disabled"} 1.0' in out
        assert 'rampart_feature_evaluations_total{feature="feat",state="default",variant="default"} 1.0' in out
        assert 'rampart_feature_evaluations_total{feature="feat",state="not_reported",variant="not_reported"} 1.0' in out

    def test_unapproved_feature_dropped_by_default(self) -> None:
        reg = CollectorRegistry()
        cfg = RampartMetricsConfig(
            allowed_features=frozenset({"approved_feat"}),
            unapproved_feature_handling="drop",
        )
        m = RampartMetrics(cfg, registry=reg)
        recorded = m.record_evaluation(_make_snapshot(feature_name="rogue_feature"))
        assert recorded is False
        assert b"rogue_feature" not in m.generate_latest()

    def test_unapproved_feature_rejected_in_reject_mode(self) -> None:
        reg = CollectorRegistry()
        cfg = RampartMetricsConfig(
            allowed_features=frozenset({"approved_feat"}),
            unapproved_feature_handling="reject",
        )
        m = RampartMetrics(cfg, registry=reg)
        with pytest.raises(ValueError, match="not in the allowed_features allowlist"):
            m.record_evaluation(_make_snapshot(feature_name="rogue_feature"))

    def test_unknown_variant_mapped_to_unrecognised(self) -> None:
        reg = CollectorRegistry()
        cfg = RampartMetricsConfig(
            allowed_features=frozenset({"feat"}),
            feature_variants={"feat": frozenset({"v1", "v2"})},
        )
        m = RampartMetrics(cfg, registry=reg)
        # "surprise_variant" is not in {"v1", "v2"}
        m.record_evaluation(_make_snapshot(feature_name="feat", variant_label="surprise_variant"))
        out = m.generate_latest().decode("utf-8")
        assert 'variant="unrecognised"' in out
        assert "surprise_variant" not in out

    def test_overlong_variant_mapped_to_unrecognised(self) -> None:
        reg = CollectorRegistry()
        cfg = RampartMetricsConfig(
            allowed_features=frozenset({"feat"}),
            max_label_length=10,
        )
        m = RampartMetrics(cfg, registry=reg)
        m.record_evaluation(_make_snapshot(feature_name="feat", variant_label="a_very_long_variant_name"))
        out = m.generate_latest().decode("utf-8")
        assert 'variant="unrecognised"' in out
        assert "a_very_long_variant_name" not in out


# ── 4. Request Metrics & Outcome Classification ───────────────────────────────

class TestRequestMetrics:
    """Request count and duration observations with outcome classification."""

    def test_classify_http_outcome_values(self) -> None:
        assert classify_http_outcome(200) == OUTCOME_HTTP_SUCCESS
        assert classify_http_outcome(201) == OUTCOME_HTTP_SUCCESS
        assert classify_http_outcome(304) == OUTCOME_HTTP_SUCCESS
        assert classify_http_outcome(400) == OUTCOME_HTTP_ERROR
        assert classify_http_outcome(404) == OUTCOME_HTTP_ERROR
        assert classify_http_outcome(500) == OUTCOME_HTTP_ERROR
        assert classify_http_outcome(503) == OUTCOME_HTTP_ERROR
        assert classify_http_outcome(None) == OUTCOME_HTTP_ERROR

    def test_request_deduplication_single_feature(self) -> None:
        """Multiple evaluations of the same feature in a request only record 1 request observation."""
        reg = CollectorRegistry()
        cfg = RampartMetricsConfig(allowed_features=frozenset({"feat"}))
        m = RampartMetrics(cfg, registry=reg)

        snap1 = _make_snapshot(feature_name="feat", variant_label="v1")
        snap2 = _make_snapshot(feature_name="feat", variant_label="v1")

        scope: dict[str, Any] = {"state": {}}
        m.record_request([snap1, snap2], scope=scope, status_code=200, duration=0.042)

        out = m.generate_latest().decode("utf-8")
        # 2 evaluations
        assert 'rampart_feature_evaluations_total{feature="feat",state="assigned",variant="v1"} 2.0' in out
        # But only 1 HTTP request count!
        assert 'rampart_http_requests_total{feature="feat",outcome="http_success",variant="v1"} 1.0' in out
        # Duration histogram observed 1 time
        assert 'rampart_http_request_duration_seconds_count{feature="feat",outcome="http_success",variant="v1"} 1.0' in out

    def test_calling_record_request_twice_on_same_scope_is_idempotent(self) -> None:
        """Calling record_request on the same scope twice must not double-count."""
        reg = CollectorRegistry()
        cfg = RampartMetricsConfig(allowed_features=frozenset({"feat"}))
        m = RampartMetrics(cfg, registry=reg)

        snap = _make_snapshot(feature_name="feat", variant_label="v1")
        scope: dict[str, Any] = {"state": {}}

        m.record_request([snap], scope=scope, status_code=200, duration=0.01)
        m.record_request([snap], scope=scope, status_code=200, duration=0.01)

        out = m.generate_latest().decode("utf-8")
        assert 'rampart_http_requests_total{feature="feat",outcome="http_success",variant="v1"} 1.0' in out

    def test_primary_feature_attribution_policy(self) -> None:
        """When primary_feature is set, only that feature receives request count & duration."""
        reg = CollectorRegistry()
        cfg = RampartMetricsConfig(
            allowed_features=frozenset({"primary_feat", "secondary_feat"}),
            primary_feature="primary_feat",
        )
        m = RampartMetrics(cfg, registry=reg)

        snap1 = _make_snapshot(feature_name="primary_feat", variant_label="v1")
        snap2 = _make_snapshot(feature_name="secondary_feat", variant_label="v2")

        m.record_request([snap1, snap2], scope={"state": {}}, status_code=200, duration=0.05)

        out = m.generate_latest().decode("utf-8")
        # Both evaluations are recorded
        assert 'rampart_feature_evaluations_total{feature="primary_feat",state="assigned",variant="v1"} 1.0' in out
        assert 'rampart_feature_evaluations_total{feature="secondary_feat",state="assigned",variant="v2"} 1.0' in out
        # But request metrics only attribute to primary_feat
        assert 'rampart_http_requests_total{feature="primary_feat",outcome="http_success",variant="v1"} 1.0' in out
        assert 'rampart_http_requests_total{feature="secondary_feat"' not in out

    def test_uninstrumented_requests_omitted_by_default(self) -> None:
        """Requests with no feature evaluations do not emit request metrics by default."""
        reg = CollectorRegistry()
        cfg = RampartMetricsConfig(
            allowed_features=frozenset({"feat"}),
            record_uninstrumented_requests=False,
        )
        m = RampartMetrics(cfg, registry=reg)
        m.record_request([], scope={"state": {}}, status_code=200, duration=0.01)
        assert b"rampart_http_requests_total{" not in m.generate_latest()

    def test_uninstrumented_requests_recorded_when_configured(self) -> None:
        """Requests with no feature evaluations record under feature='none' if enabled."""
        reg = CollectorRegistry()
        cfg = RampartMetricsConfig(
            allowed_features=frozenset({"feat"}),
            record_uninstrumented_requests=True,
        )
        m = RampartMetrics(cfg, registry=reg)
        m.record_request([], scope={"state": {}}, status_code=200, duration=0.01)
        out = m.generate_latest().decode("utf-8")
        assert 'rampart_http_requests_total{feature="none",outcome="http_success",variant="none"} 1.0' in out


# ── 5. Full Middleware Integration Tests ──────────────────────────────────────

class TestMiddlewareMetricsIntegration:
    """End-to-end integration of RampartMetrics with RampartMiddleware."""

    def test_successful_request_records_success_outcome_and_duration(self) -> None:
        reg = CollectorRegistry()
        cfg = RampartMetricsConfig(allowed_features=frozenset({FEATURE_NAME}))
        metrics = RampartMetrics(cfg, registry=reg)

        app = FastAPI()
        app.add_middleware(RampartMiddleware, metrics=metrics)
        client_mock = _make_client_with_flag(variant="treatment_a")

        @app.get("/checkout")
        def checkout():
            evaluate(
                client_mock,
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
            return {"status": "ok"}

        client = TestClient(app)
        res = client.get("/checkout")
        assert res.status_code == 200

        out = metrics.generate_latest().decode("utf-8")
        assert f'rampart_feature_evaluations_total{{feature="{FEATURE_NAME}",state="assigned",variant="treatment_a"}} 1.0' in out
        assert f'rampart_http_requests_total{{feature="{FEATURE_NAME}",outcome="http_success",variant="treatment_a"}} 1.0' in out
        assert f'rampart_http_request_duration_seconds_count{{feature="{FEATURE_NAME}",outcome="http_success",variant="treatment_a"}} 1.0' in out

    def test_http_4xx_classified_as_http_error(self) -> None:
        reg = CollectorRegistry()
        cfg = RampartMetricsConfig(allowed_features=frozenset({FEATURE_NAME}))
        metrics = RampartMetrics(cfg, registry=reg)

        app = FastAPI()
        app.add_middleware(RampartMiddleware, metrics=metrics)
        client_mock = _make_client_with_flag(variant="treatment_a")

        @app.get("/client_fail")
        def client_fail(response: Response):
            evaluate(
                client_mock,
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
            response.status_code = 400
            return {"error": "bad_request"}

        client = TestClient(app)
        res = client.get("/client_fail")
        assert res.status_code == 400

        out = metrics.generate_latest().decode("utf-8")
        assert f'rampart_http_requests_total{{feature="{FEATURE_NAME}",outcome="http_error",variant="treatment_a"}} 1.0' in out

    def test_http_5xx_application_crash_classified_as_http_error(self) -> None:
        reg = CollectorRegistry()
        cfg = RampartMetricsConfig(allowed_features=frozenset({FEATURE_NAME}))
        metrics = RampartMetrics(cfg, registry=reg)

        app = FastAPI()
        app.add_middleware(RampartMiddleware, metrics=metrics)
        client_mock = _make_client_with_flag(variant="treatment_a")

        @app.get("/server_crash")
        def server_crash():
            evaluate(
                client_mock,
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
            raise RuntimeError("Database disconnect")

        client = TestClient(app, raise_server_exceptions=False)
        res = client.get("/server_crash")
        assert res.status_code == 500

        out = metrics.generate_latest().decode("utf-8")
        assert f'rampart_http_requests_total{{feature="{FEATURE_NAME}",outcome="http_error",variant="treatment_a"}} 1.0' in out

    def test_evaluation_error_classified_as_http_error(self) -> None:
        reg = CollectorRegistry()
        cfg = RampartMetricsConfig(allowed_features=frozenset({FEATURE_NAME}))
        metrics = RampartMetrics(cfg, registry=reg)

        app = FastAPI()
        app.add_middleware(RampartMiddleware, metrics=metrics)
        bad_client = _client_raising_pii_sdk_error()

        @app.get("/flaky")
        def flaky():
            evaluate(
                bad_client,
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
            return {"ok": True}

        client = TestClient(app)
        res = client.get("/flaky")
        assert res.status_code == 500

        # Evaluation failed so 0 feature evaluations were recorded
        assert b"rampart_feature_evaluations_total{" not in metrics.generate_latest()

    def test_streaming_response_failure_classified_as_http_error(self) -> None:
        reg = CollectorRegistry()
        cfg = RampartMetricsConfig(allowed_features=frozenset({FEATURE_NAME}))
        metrics = RampartMetrics(cfg, registry=reg)

        app = FastAPI()
        app.add_middleware(RampartMiddleware, metrics=metrics)
        client_mock = _make_client_with_flag(variant="treatment_a")
        bad_client = _client_raising_pii_sdk_error()

        async def stream_gen():
            # First evaluate valid flag
            evaluate(
                client_mock,
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
            yield b"chunk1"
            # Now simulate SDK crash mid-stream
            evaluate(
                bad_client,
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )

        @app.get("/stream_fail")
        def stream_fail():
            return StreamingResponse(stream_gen())

        client = TestClient(app, raise_server_exceptions=True)
        with pytest.raises(RampartEvaluationError):
            client.get("/stream_fail")

        out = metrics.generate_latest().decode("utf-8")
        # 1 valid evaluation was recorded
        assert f'rampart_feature_evaluations_total{{feature="{FEATURE_NAME}",state="assigned",variant="treatment_a"}} 1.0' in out
        # Mid-stream error classifies outcome as http_error
        assert f'rampart_http_requests_total{{feature="{FEATURE_NAME}",outcome="http_error",variant="treatment_a"}} 1.0' in out

    def test_request_cancellation_records_http_error_and_evaluations(self) -> None:
        reg = CollectorRegistry()
        cfg = RampartMetricsConfig(allowed_features=frozenset({FEATURE_NAME}))
        metrics = RampartMetrics(cfg, registry=reg)

        app = FastAPI()
        app.add_middleware(RampartMiddleware, metrics=metrics)
        client_mock = _make_client_with_flag(variant="treatment_a")
        eval_ran = asyncio.Event()

        @app.get("/cancel_metrics")
        async def cancel_metrics():
            evaluate(
                client_mock,
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
            eval_ran.set()
            await asyncio.sleep(10.0)

        scope: dict[str, Any] = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": "GET",
            "path": "/cancel_metrics",
            "raw_path": b"/cancel_metrics",
            "query_string": b"",
            "headers": [],
        }

        async def _run() -> None:
            task = asyncio.create_task(app(scope, lambda: asyncio.sleep(1), lambda m: asyncio.sleep(0)))
            await asyncio.wait_for(eval_ran.wait(), timeout=1.0)
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

        asyncio.run(_run())

        out = metrics.generate_latest().decode("utf-8")
        assert f'rampart_feature_evaluations_total{{feature="{FEATURE_NAME}",state="assigned",variant="treatment_a"}} 1.0' in out
        assert f'rampart_http_requests_total{{feature="{FEATURE_NAME}",outcome="http_error",variant="treatment_a"}} 1.0' in out

    def test_integration_via_on_evaluations_callback(self) -> None:
        """Metrics can alternatively be wired via on_evaluations callback."""
        reg = CollectorRegistry()
        cfg = RampartMetricsConfig(allowed_features=frozenset({FEATURE_NAME}))
        metrics = RampartMetrics(cfg, registry=reg)

        app = FastAPI()
        app.add_middleware(RampartMiddleware, on_evaluations=metrics.on_evaluations)
        client_mock = _make_client_with_flag(variant="treatment_a")

        @app.get("/via_cb")
        def via_cb():
            evaluate(
                client_mock,
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
            return {"status": "ok"}

        client = TestClient(app)
        res = client.get("/via_cb")
        assert res.status_code == 200

        out = metrics.generate_latest().decode("utf-8")
        assert f'rampart_http_requests_total{{feature="{FEATURE_NAME}",outcome="http_success",variant="treatment_a"}} 1.0' in out

    def test_fastapi_metrics_endpoint_scraping(self) -> None:
        """Prometheus can scrape the /metrics endpoint exposed by FastAPI."""
        reg = CollectorRegistry()
        cfg = RampartMetricsConfig(allowed_features=frozenset({FEATURE_NAME}))
        metrics = RampartMetrics(cfg, registry=reg)

        app = FastAPI()
        app.add_middleware(RampartMiddleware, metrics=metrics)
        client_mock = _make_client_with_flag(variant="treatment_a")

        @app.get("/checkout")
        def checkout():
            evaluate(
                client_mock,
                feature_name=FEATURE_NAME,
                identity=IDENTITY,
                allowed_variants=ALLOWED_VARIANTS,
            )
            return {"ok": True}

        @app.get("/metrics")
        def get_metrics():
            return Response(content=metrics.generate_latest(), media_type=CONTENT_TYPE_LATEST)

        client = TestClient(app)
        # 1. Hit checkout
        client.get("/checkout")

        # 2. Scrape /metrics
        metrics_res = client.get("/metrics")
        assert metrics_res.status_code == 200
        assert metrics_res.headers["content-type"] == CONTENT_TYPE_LATEST
        assert f'rampart_http_requests_total{{feature="{FEATURE_NAME}",outcome="http_success",variant="treatment_a"}} 1.0' in metrics_res.text


# ── 6. Security & PII Non-Exposure in Exported Metrics ────────────────────────

class TestSecurityAndPIINonExposure:
    """Guarantees zero PII, credentials, or arbitrary values in Prometheus exposition."""

    def test_exported_metrics_do_not_contain_pii_or_tokens(self) -> None:
        reg = CollectorRegistry()
        cfg = RampartMetricsConfig(
            allowed_features=frozenset({FEATURE_NAME}),
            feature_variants={FEATURE_NAME: frozenset({"treatment_a"})},
        )
        metrics = RampartMetrics(cfg, registry=reg)

        app = FastAPI()
        app.add_middleware(RampartMiddleware, metrics=metrics)
        client_mock = _make_client_with_flag(variant="treatment_a")

        @app.get("/user_action")
        def user_action():
            # Identity and traits with fake sensitive information
            evaluate(
                client_mock,
                feature_name=FEATURE_NAME,
                identity=_FAKE_IDENTITY_EMAIL,
                allowed_variants=ALLOWED_VARIANTS,
                traits={"secret_token": _FAKE_API_TOKEN, "url": _FAKE_API_URL},
            )
            return {"done": True}

        client = TestClient(app)
        client.get("/user_action")

        raw_metrics = metrics.generate_latest().decode("utf-8")
        assert _FAKE_IDENTITY_EMAIL not in raw_metrics, "Identity email found in exported metrics!"
        assert _FAKE_API_TOKEN not in raw_metrics, "API token found in exported metrics!"
        assert _FAKE_API_URL not in raw_metrics, "API URL found in exported metrics!"
        assert "secret_token" not in raw_metrics, "Trait key found in exported metrics!"
