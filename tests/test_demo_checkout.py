"""Unit and integration tests for RAMPART E2E demo checkout service.

Proves:
1. Disabled Flagsmith results never generate control or treatment metrics.
2. Standard flags with no variant never generate control or treatment metrics.
3. Genuine SDK evaluation results determine the variant.
4. Query parameters cannot override assignments.
5. Identity names cannot force assignments.
6. Missing variants are handled explicitly.
7. HTTP errors are attributed strictly to the actual evaluated variant.
8. Traffic generator counts only genuine assignments and warns on disabled flags.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from flagsmith.models import Flag, Flags

from examples.demo_checkout.config import (
    ALLOWED_VARIANTS,
    FEATURE_NAME,
)
from examples.demo_checkout.flagsmith_client import DemoFlagsmithClient
from examples.demo_checkout.service import create_app
from rampart.metrics import CONTENT_TYPE_LATEST, generate_latest


class MockFlagsmithSDKClient:
    """Mock Flagsmith SDK client producing controlled, genuine Flag models."""

    def __init__(self, flag_map: dict[str, Flag] | None = None, default_flag: Flag | None = None) -> None:
        self.flag_map = flag_map or {}
        self.default_flag = default_flag or Flag(
            enabled=False,
            value=None,
            feature_id=299166,
            feature_name=FEATURE_NAME,
            variant=None,
        )

    def get_identity_flags(self, identifier: str, traits: dict | None = None, *, transient: bool = True) -> Flags:
        flag = self.flag_map.get(identifier, self.default_flag)
        return Flags(flags={flag.feature_name: flag})


@pytest.fixture
def disabled_fixture():
    """Client where feature is disabled in Flagsmith."""
    flag = Flag(
        enabled=False,
        value=None,
        feature_id=299166,
        feature_name=FEATURE_NAME,
        variant=None,
    )
    sdk_client = MockFlagsmithSDKClient(default_flag=flag)
    fs_client = DemoFlagsmithClient(client=sdk_client)
    app, metrics = create_app(flagsmith_client=fs_client)
    return TestClient(app, raise_server_exceptions=False), metrics


@pytest.fixture
def standard_flag_fixture():
    """Client where feature is enabled as a standard Boolean flag with no variants."""
    flag = Flag(
        enabled=True,
        value="banner_standard_v1",
        feature_id=299166,
        feature_name=FEATURE_NAME,
        variant=None,
    )
    sdk_client = MockFlagsmithSDKClient(default_flag=flag)
    fs_client = DemoFlagsmithClient(client=sdk_client)
    app, metrics = create_app(flagsmith_client=fs_client)
    return TestClient(app, raise_server_exceptions=False), metrics


@pytest.fixture
def multivariate_fixture():
    """Client with authentic multivariate distribution: control and treatment."""
    flags = {
        "user_control_1": Flag(
            enabled=True,
            value="banner_control",
            feature_id=299166,
            feature_name=FEATURE_NAME,
            variant="control",
        ),
        "user_treatment_1": Flag(
            enabled=True,
            value="banner_treatment",
            feature_id=299166,
            feature_name=FEATURE_NAME,
            variant="treatment",
        ),
    }
    sdk_client = MockFlagsmithSDKClient(flag_map=flags)
    fs_client = DemoFlagsmithClient(client=sdk_client)
    app, metrics = create_app(flagsmith_client=fs_client)
    return TestClient(app, raise_server_exceptions=False), metrics


class TestProvenanceAndMetricsSafety:
    """Rigorous tests proving genuine provenance and absence of fabricated metrics."""

    def test_disabled_flag_never_generates_control_or_treatment_metrics(self, disabled_fixture):
        client, metrics = disabled_fixture
        res = client.get("/checkout?identity=any_user")
        assert res.status_code == 200
        data = res.json()
        assert data["state"] == "disabled"
        assert data["variant"] == "disabled"
        assert data["enabled"] is False

        raw = generate_latest(metrics.registry).decode("utf-8")
        # Must record disabled state
        assert f'rampart_feature_evaluations_total{{feature="{FEATURE_NAME}",state="disabled",variant="disabled"}} 1.0' in raw
        assert f'rampart_http_requests_total{{feature="{FEATURE_NAME}",outcome="http_success",variant="disabled"}} 1.0' in raw

        # Must NEVER record control or treatment metrics
        assert 'variant="control"' not in raw
        assert 'variant="treatment"' not in raw

    def test_standard_flag_with_no_variant_never_generates_control_or_treatment_metrics(self, standard_flag_fixture):
        client, metrics = standard_flag_fixture
        res = client.get("/checkout?identity=any_user")
        assert res.status_code == 200
        data = res.json()
        assert data["state"] == "not_reported"
        assert data["variant"] == "not_reported"
        assert data["enabled"] is True

        raw = generate_latest(metrics.registry).decode("utf-8")
        assert f'rampart_feature_evaluations_total{{feature="{FEATURE_NAME}",state="not_reported",variant="not_reported"}} 1.0' in raw
        assert f'rampart_http_requests_total{{feature="{FEATURE_NAME}",outcome="http_success",variant="not_reported"}} 1.0' in raw

        assert 'variant="control"' not in raw
        assert 'variant="treatment"' not in raw

    def test_genuine_sdk_evaluation_results_determine_variant(self, multivariate_fixture):
        client, metrics = multivariate_fixture

        # Evaluate user assigned to control by SDK
        res_c = client.get("/checkout?identity=user_control_1")
        assert res_c.status_code == 200
        assert res_c.json()["variant"] == "control"
        assert res_c.json()["state"] == "assigned"

        # Evaluate user assigned to treatment by SDK
        res_t = client.get("/checkout?identity=user_treatment_1")
        assert res_t.status_code == 200
        assert res_t.json()["variant"] == "treatment"
        assert res_t.json()["state"] == "assigned"

        raw = generate_latest(metrics.registry).decode("utf-8")
        assert f'rampart_feature_evaluations_total{{feature="{FEATURE_NAME}",state="assigned",variant="control"}} 1.0' in raw
        assert f'rampart_feature_evaluations_total{{feature="{FEATURE_NAME}",state="assigned",variant="treatment"}} 1.0' in raw
        assert f'rampart_http_requests_total{{feature="{FEATURE_NAME}",outcome="http_success",variant="control"}} 1.0' in raw
        assert f'rampart_http_requests_total{{feature="{FEATURE_NAME}",outcome="http_success",variant="treatment"}} 1.0' in raw

    def test_query_parameters_cannot_override_assignments(self, multivariate_fixture):
        client, metrics = multivariate_fixture

        # Attempt to force variant=treatment on an identity evaluating to control
        res = client.get("/checkout?identity=user_control_1&variant=treatment")
        assert res.status_code == 200
        # Must strictly preserve genuine SDK result (control)
        assert res.json()["variant"] == "control"

        raw = generate_latest(metrics.registry).decode("utf-8")
        assert f'rampart_http_requests_total{{feature="{FEATURE_NAME}",outcome="http_success",variant="control"}} 1.0' in raw
        assert 'variant="treatment"' not in raw

    def test_identity_names_cannot_force_assignments(self):
        """Identity name containing 'treatment' cannot force treatment when SDK evaluates otherwise."""
        # SDK evaluates everyone to control
        sdk_client = MockFlagsmithSDKClient(default_flag=Flag(
            enabled=True,
            value="val",
            feature_id=299166,
            feature_name=FEATURE_NAME,
            variant="control",
        ))
        fs_client = DemoFlagsmithClient(client=sdk_client)
        app, metrics = create_app(flagsmith_client=fs_client)
        client = TestClient(app, raise_server_exceptions=False)

        res = client.get("/checkout?identity=force_treatment_user_999")
        assert res.status_code == 200
        assert res.json()["variant"] == "control"

    def test_http_errors_attributed_to_actual_evaluated_variant(self, multivariate_fixture):
        client, metrics = multivariate_fixture

        # Simulate failure for treatment user
        res_err = client.get("/checkout?identity=user_treatment_1&simulate_error=true")
        assert res_err.status_code == 500
        assert res_err.json()["detail"]["variant"] == "treatment"

        raw = generate_latest(metrics.registry).decode("utf-8")
        assert f'rampart_http_requests_total{{feature="{FEATURE_NAME}",outcome="http_error",variant="treatment"}} 1.0' in raw
        assert f'rampart_feature_evaluations_total{{feature="{FEATURE_NAME}",state="assigned",variant="treatment"}} 1.0' in raw

    def test_traffic_generator_detects_disabled_feature(self, disabled_fixture):
        """Traffic generator accurately tallies disabled responses and does not report thresholds met."""
        from examples.demo_checkout.generate_traffic import run_traffic
        from unittest.mock import patch

        client, _ = disabled_fixture

        # Patch send_request to route through test client
        def mock_send_request(url, params):
            res = client.get("/checkout", params=params)
            return res.status_code, res.json()

        with patch("examples.demo_checkout.generate_traffic.send_request", side_effect=mock_send_request):
            stats = run_traffic(total_requests=20, delay_seconds=0.0)

        assert stats["disabled"] == 20
        assert stats["control_success"] == 0
        assert stats["treatment_success"] == 0
