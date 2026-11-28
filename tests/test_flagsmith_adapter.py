"""Comprehensive tests for Flagsmith Management API integration layer.

Covers:
- Authentication headers and credential redaction
- Cloud and self-hosted configuration URLs
- Complete pagination, loop detection, and malicious next-page URL rejection
- Feature state filtering, V1/V2 version selection, and latest state selection
- Multivariate option and allocation joins
- Segment rules and feature-segment mapping joins
- Unsupported targeting constructs and completeness status
- Fingerprint determinism, permutation invariance, and sensitivity to changes
- Connection testing across all stages and failure modes
- Timeouts, rate limits, server errors, and malformed JSON
- SSRF protection (localhost, private IPs, cloud metadata, insecure schemes)
- Cross-origin redirect credential protections
- Read-only contract verification
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Callable

import httpx
import pytest

from app.integrations.flagsmith.adapter import FlagsmithAdapter
from app.integrations.flagsmith.client import FlagsmithManagementClient
from app.integrations.flagsmith.config import FlagsmithIntegrationConfig
from app.integrations.flagsmith.exceptions import (
    FlagsmithAuthenticationError,
    FlagsmithInvalidResponseError,
    FlagsmithNotFoundError,
    FlagsmithPaginationError,
    FlagsmithPermissionError,
    FlagsmithRateLimitError,
    FlagsmithServerError,
    FlagsmithSSRFError,
)
from app.integrations.flagsmith.fingerprint import compute_configuration_fingerprint
from app.integrations.flagsmith.models import (
    FlagsmithConfigurationSnapshot,
    FlagsmithFeature,
    FlagsmithFeatureState,
    FlagsmithMultivariateAllocation,
    FlagsmithMultivariateOption,
    FlagsmithSegment,
    FlagsmithSegmentCondition,
    FlagsmithSegmentRule,
    FlagsmithSnapshotCompleteness,
)
from app.integrations.flagsmith.normalizer import FlagsmithNormalizer
from app.integrations.flagsmith.ssrf import validate_url_target


# ── Mock Data Fixtures ────────────────────────────────────────────────────────

SAMPLE_PROJECT = {
    "id": 101,
    "name": "Payments Service",
    "uuid": "proj-uuid-101",
    "organisation": 1,
    "hide_disabled_flags": False,
}

SAMPLE_ENVIRONMENT = {
    "id": 201,
    "name": "production",
    "api_key": "prod_env_secret_key_12345",
    "project": 101,
    "use_v2_feature_versioning": True,
    "allow_client_traits": True,
}

SAMPLE_FEATURES = [
    {
        "id": 301,
        "name": "new_checkout_flow",
        "type": "MULTIVARIATE",
        "default_enabled": False,
        "initial_value": "control",
        "description": "Checkout experience rollout",
        "project": 101,
    },
    {
        "id": 302,
        "name": "enable_instant_refunds",
        "type": "FLAG",
        "default_enabled": True,
        "initial_value": None,
        "description": "Instant refund processing",
        "project": 101,
    },
]

SAMPLE_MV_OPTIONS = [
    {
        "id": 401,
        "feature": 301,
        "type": "unicode",
        "string_value": "treatment_a",
        "key": "variant_a",
        "default_percentage_allocation": 0.0,
    },
    {
        "id": 402,
        "feature": 301,
        "type": "unicode",
        "string_value": "treatment_b",
        "key": "variant_b",
        "default_percentage_allocation": 0.0,
    },
]

SAMPLE_SEGMENTS = [
    {
        "id": 501,
        "name": "beta_testers",
        "description": "Internal and external beta testers",
        "project": 101,
        "rules": [
            {
                "type": "ALL",
                "rules": [],
                "conditions": [
                    {
                        "operator": "EQUAL",
                        "property": "is_beta",
                        "value": "true",
                    }
                ],
            }
        ],
    }
]

SAMPLE_FEATURE_SEGMENTS = [
    {
        "id": 601,
        "feature": 301,
        "segment": 501,
        "environment": 201,
        "priority": 0,
    }
]

SAMPLE_FEATURE_STATES = [
    {
        "id": 701,
        "feature": 301,
        "environment": 201,
        "enabled": True,
        "feature_state_value": "control",
        "identity": None,
        "feature_segment": None,
        "live_from": "2026-11-01T00:00:00Z",
        "version": 1,
        "deleted_at": None,
        "environment_feature_version": "v2-uuid-001",
        "multivariate_feature_state_values": [
            {
                "id": 801,
                "multivariate_feature_option": 401,
                "percentage_allocation": 30.0,
            },
            {
                "id": 802,
                "multivariate_feature_option": 402,
                "percentage_allocation": 20.0,
            },
        ],
    },
    {
        "id": 702,
        "feature": 302,
        "environment": 201,
        "enabled": True,
        "feature_state_value": True,
        "identity": None,
        "feature_segment": None,
        "live_from": "2026-11-01T00:00:00Z",
        "version": 1,
        "deleted_at": None,
        "environment_feature_version": "v2-uuid-002",
        "multivariate_feature_state_values": [],
    },
]


def make_mock_client(
    handler: Callable[[httpx.Request], httpx.Response],
    api_url: str = "https://api.flagsmith.com/api/v1",
    master_key: str = "test_master_api_key_valid_12345",
    allow_private_ips: bool = False,
    allow_insecure_http: bool = False,
) -> tuple[FlagsmithManagementClient, FlagsmithIntegrationConfig]:
    config = FlagsmithIntegrationConfig(
        api_url=api_url,
        master_api_key=master_key,
        allow_private_ips=allow_private_ips,
        allow_insecure_http=allow_insecure_http,
    )
    transport = httpx.MockTransport(handler)
    http_client = httpx.Client(
        transport=transport,
        headers={"Authorization": f"Api-Key {master_key}"},
    )
    client = FlagsmithManagementClient(config, http_client=http_client)
    return client, config


# ── Test Classes ──────────────────────────────────────────────────────────────


class TestConfigurationAndCredentials:
    def test_config_masks_master_api_key_in_repr_and_dict(self) -> None:
        raw_key = "super_secret_master_key_9999"
        config = FlagsmithIntegrationConfig(
            api_url="https://api.flagsmith.com/api/v1",
            master_api_key=raw_key,
        )

        assert raw_key not in repr(config)
        assert raw_key not in str(config)
        assert "********" in repr(config)

        safe_dict = config.to_safe_dict()
        assert safe_dict["master_api_key"] == "********"
        assert raw_key not in json.dumps(safe_dict)

        # Raw key accessible only via explicit getter
        assert config.get_raw_master_api_key() == raw_key

    def test_config_normalizes_api_url(self) -> None:
        config1 = FlagsmithIntegrationConfig(
            api_url="https://api.flagsmith.com",
            master_api_key="valid_key_12345",
        )
        assert config1.api_url == "https://api.flagsmith.com/api/v1"

        config2 = FlagsmithIntegrationConfig(
            api_url="https://self-hosted.internal/api/v1/",
            master_api_key="valid_key_12345",
            allow_private_ips=True,
        )
        assert config2.api_url == "https://self-hosted.internal/api/v1"

    def test_config_rejects_empty_or_short_key(self) -> None:
        with pytest.raises(ValueError):
            FlagsmithIntegrationConfig(
                api_url="https://api.flagsmith.com/api/v1",
                master_api_key="short",
            )


class TestSSRFAndRedirectProtection:
    def test_insecure_http_rejected_by_default(self) -> None:
        with pytest.raises(FlagsmithSSRFError) as exc_info:
            validate_url_target("http://api.flagsmith.com/api/v1")
        assert "HTTPS is required" in exc_info.value.message

    def test_insecure_http_allowed_when_explicitly_configured(self) -> None:
        # Should not raise
        validate_url_target(
            "http://example.com/api/v1",
            allow_insecure_http=True,
        )

    def test_localhost_and_loopback_rejected(self) -> None:
        for target in [
            "https://localhost/api/v1",
            "https://127.0.0.1/api/v1",
            "https://127.0.0.99/api/v1",
        ]:
            with pytest.raises(FlagsmithSSRFError):
                validate_url_target(target)

    def test_cloud_metadata_ip_rejected(self) -> None:
        metadata_urls = [
            "https://169.254.169.254/latest/meta-data/",
            "https://169.254.170.2/v2/metadata",
        ]
        for url in metadata_urls:
            with pytest.raises(FlagsmithSSRFError):
                validate_url_target(url)

    def test_unsupported_schemes_rejected(self) -> None:
        for bad_url in [
            "ftp://api.flagsmith.com/file",
            "file:///etc/passwd",
            "gopher://api.flagsmith.com",
        ]:
            with pytest.raises(FlagsmithSSRFError):
                validate_url_target(bad_url)

    def test_cross_origin_redirect_rejected(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/api/v1/projects/":
                return httpx.Response(
                    status_code=302,
                    headers={"Location": "https://attacker-controlled.com/stolen"},
                )
            return httpx.Response(status_code=200, json=[])

        client, _ = make_mock_client(handler)
        with pytest.raises(FlagsmithSSRFError) as exc:
            client.get_projects()
        assert "untrusted origin" in exc.value.message


class TestClientAuthenticationAndErrors:
    def test_authorization_header_sent(self) -> None:
        captured_auth = None

        def handler(request: httpx.Request) -> httpx.Response:
            nonlocal captured_auth
            captured_auth = request.headers.get("Authorization")
            return httpx.Response(status_code=200, json=[SAMPLE_PROJECT])

        client, config = make_mock_client(handler)
        projects = client.get_projects()

        assert len(projects) == 1
        assert captured_auth == f"Api-Key {config.get_raw_master_api_key()}"

    def test_401_authentication_failure_maps_to_typed_error(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(status_code=401, json={"detail": "Invalid API Key"})

        client, _ = make_mock_client(handler)
        with pytest.raises(FlagsmithAuthenticationError) as exc:
            client.get_projects()
        assert exc.value.status_code == 401
        assert "authentication failed" in exc.value.message.lower()

    def test_403_permission_denied_maps_to_typed_error(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(status_code=403, json={"detail": "Forbidden"})

        client, _ = make_mock_client(handler)
        with pytest.raises(FlagsmithPermissionError) as exc:
            client.get_projects()
        assert exc.value.status_code == 403

    def test_404_not_found_maps_to_typed_error(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(status_code=404, json={"detail": "Not found"})

        client, _ = make_mock_client(handler)
        with pytest.raises(FlagsmithNotFoundError) as exc:
            client.get_project(99999)
        assert exc.value.status_code == 404

    def test_429_rate_limit_maps_to_typed_error(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(status_code=429, json={"detail": "Request was throttled."})

        client, _ = make_mock_client(handler)
        with pytest.raises(FlagsmithRateLimitError):
            client.get_projects()

    def test_500_server_error_maps_to_typed_error(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(status_code=502, text="Bad Gateway")

        client, _ = make_mock_client(handler)
        with pytest.raises(FlagsmithServerError) as exc:
            client.get_projects()
        assert exc.value.status_code == 502

    def test_malformed_json_response_raises_invalid_response_error(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(status_code=200, text="NOT_JSON_BODY")

        client, _ = make_mock_client(handler)
        with pytest.raises(FlagsmithInvalidResponseError):
            client.get_projects()


class TestPaginationAndLoopDetection:
    def test_complete_multi_page_pagination(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            page = request.url.params.get("page")
            if page is None or page == "1":
                return httpx.Response(
                    status_code=200,
                    json={
                        "count": 3,
                        "next": "https://api.flagsmith.com/api/v1/environments/env_key/featurestates/?page=2",
                        "previous": None,
                        "results": [{"id": 1}, {"id": 2}],
                    },
                )
            elif page == "2":
                return httpx.Response(
                    status_code=200,
                    json={
                        "count": 3,
                        "next": None,
                        "previous": "https://api.flagsmith.com/api/v1/environments/env_key/featurestates/?page=1",
                        "results": [{"id": 3}],
                    },
                )
            return httpx.Response(status_code=404)

        client, _ = make_mock_client(handler)
        items = client.get_environment_featurestates("env_key")
        assert len(items) == 3
        assert [it["id"] for it in items] == [1, 2, 3]

    def test_pagination_loop_detected_and_raised(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            # Self-referencing next page
            return httpx.Response(
                status_code=200,
                json={
                    "count": 10,
                    "next": "https://api.flagsmith.com/api/v1/projects/",
                    "results": [{"id": 1}],
                },
            )

        client, _ = make_mock_client(handler)
        with pytest.raises(FlagsmithPaginationError) as exc:
            client.get_projects()
        assert "loop detected" in exc.value.message.lower()

    def test_malicious_next_page_origin_rejected(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                status_code=200,
                json={
                    "count": 10,
                    "next": "https://evil-harvest-server.com/api/v1/projects/?page=2",
                    "results": [{"id": 1}],
                },
            )

        client, _ = make_mock_client(handler)
        with pytest.raises(FlagsmithPaginationError) as exc:
            client.get_projects()
        assert "origin" in exc.value.message.lower()


class TestNormalizationAndVersionSelection:
    def test_identity_overrides_and_soft_deleted_filtered_out(self) -> None:
        normalizer = FlagsmithNormalizer()
        now = datetime.now(timezone.utc).isoformat()
        states = [
            # Standard valid state
            {
                "id": 1,
                "feature": 10,
                "environment": 1,
                "identity": None,
                "feature_segment": None,
                "live_from": now,
                "version": 1,
                "deleted_at": None,
            },
            # Identity override -> must be excluded
            {
                "id": 2,
                "feature": 10,
                "environment": 1,
                "identity": 999,
                "feature_segment": None,
                "live_from": now,
                "version": 1,
                "deleted_at": None,
            },
            # Soft-deleted state -> must be excluded
            {
                "id": 3,
                "feature": 10,
                "environment": 1,
                "identity": None,
                "feature_segment": None,
                "live_from": now,
                "version": 1,
                "deleted_at": now,
            },
        ]

        feature = FlagsmithFeature(
            id=10,
            name="test_flag",
            type="FLAG",
            default_enabled=False,
            project=1,
        )

        normalized = normalizer.normalize_feature_states(
            states,
            use_v2_versioning=False,
            features_by_id={10: feature},
        )
        assert len(normalized) == 1
        assert normalized[0].id == 1

    def test_v1_version_selection_picks_highest_version(self) -> None:
        normalizer = FlagsmithNormalizer()
        states = [
            {
                "id": 1,
                "feature": 10,
                "environment": 1,
                "identity": None,
                "feature_segment": None,
                "version": 1,
                "enabled": False,
            },
            {
                "id": 2,
                "feature": 10,
                "environment": 1,
                "identity": None,
                "feature_segment": None,
                "version": 3,
                "enabled": True,  # Latest V1 version
            },
            {
                "id": 3,
                "feature": 10,
                "environment": 1,
                "identity": None,
                "feature_segment": None,
                "version": 2,
                "enabled": False,
            },
        ]

        feature = FlagsmithFeature(
            id=10,
            name="versioned_flag",
            type="FLAG",
            default_enabled=False,
            project=1,
        )

        normalized = normalizer.normalize_feature_states(
            states,
            use_v2_versioning=False,
            features_by_id={10: feature},
        )
        assert len(normalized) == 1
        assert normalized[0].id == 2
        assert normalized[0].version == 3
        assert normalized[0].enabled is True

    def test_v2_version_selection_picks_latest_effective_live_from(self) -> None:
        normalizer = FlagsmithNormalizer()
        t1 = "2026-10-01T10:00:00Z"
        t2 = "2026-11-01T10:00:00Z"  # Latest effective live_from
        t_future = "2029-12-31T23:59:59Z"  # Future schedule (not live yet)

        states = [
            {
                "id": 10,
                "feature": 20,
                "environment": 1,
                "identity": None,
                "feature_segment": None,
                "live_from": t1,
                "enabled": False,
                "environment_feature_version": "v2-uuid-1",
            },
            {
                "id": 20,
                "feature": 20,
                "environment": 1,
                "identity": None,
                "feature_segment": None,
                "live_from": t2,
                "enabled": True,  # Active live state
                "environment_feature_version": "v2-uuid-2",
            },
            {
                "id": 30,
                "feature": 20,
                "environment": 1,
                "identity": None,
                "feature_segment": None,
                "live_from": t_future,
                "enabled": False,
                "environment_feature_version": "v2-uuid-3",
            },
        ]

        feature = FlagsmithFeature(
            id=20,
            name="v2_flag",
            type="FLAG",
            default_enabled=False,
            project=1,
        )

        normalized = normalizer.normalize_feature_states(
            states,
            use_v2_versioning=True,
            features_by_id={20: feature},
        )
        assert len(normalized) == 1
        assert normalized[0].id == 20
        assert normalized[0].enabled is True
        assert normalized[0].version_uuid == "v2-uuid-2"

    def test_multivariate_allocation_join_and_unknown_option_issue(self) -> None:
        normalizer = FlagsmithNormalizer()
        feature = FlagsmithFeature(
            id=100,
            name="mv_feat",
            type="MULTIVARIATE",
            default_enabled=False,
            project=1,
            multivariate_options=[
                FlagsmithMultivariateOption(
                    id=901,
                    feature=100,
                    type="unicode",
                    value="option_val_1",
                    key="opt1",
                )
            ],
        )

        states = [
            {
                "id": 1,
                "feature": 100,
                "environment": 1,
                "identity": None,
                "feature_segment": None,
                "enabled": True,
                "multivariate_feature_state_values": [
                    {
                        "id": 1,
                        "multivariate_feature_option": 901,
                        "percentage_allocation": 50.0,
                    },
                    {
                        "id": 2,
                        "multivariate_feature_option": 99999,  # Unknown option
                        "percentage_allocation": 20.0,
                    },
                ],
            }
        ]

        normalized = normalizer.normalize_feature_states(
            states,
            use_v2_versioning=False,
            features_by_id={100: feature},
        )
        assert len(normalized) == 1
        allocs = normalized[0].multivariate_allocations
        assert len(allocs) == 2

        # First allocation joined successfully
        assert allocs[0].option_key == "opt1"
        assert allocs[0].option_value == "option_val_1"

        # Second allocation has issue recorded
        assert allocs[1].option_key is None
        assert any("unknown option ID 99999" in issue for issue in normalizer.issues)
        assert normalizer.determine_completeness() == FlagsmithSnapshotCompleteness.PARTIAL

    def test_unsupported_segment_operator_marks_snapshot_unsupported(self) -> None:
        normalizer = FlagsmithNormalizer()
        raw_segments = [
            {
                "id": 1,
                "name": "experimental_segment",
                "project": 101,
                "rules": [
                    {
                        "type": "ALL",
                        "conditions": [
                            {
                                "operator": "MAGIC_UNSUPPORTED_OPERATOR",
                                "property": "device_brand",
                                "value": "Acme",
                            }
                        ],
                    }
                ],
            }
        ]

        segments = normalizer.normalize_segments(raw_segments)
        assert len(segments) == 1
        assert any("MAGIC_UNSUPPORTED_OPERATOR" in issue for issue in normalizer.issues)
        assert normalizer.determine_completeness() == FlagsmithSnapshotCompleteness.UNSUPPORTED


class TestConfigurationFingerprinting:
    def build_test_snapshot(self) -> FlagsmithConfigurationSnapshot:
        feature = FlagsmithFeature(
            id=1,
            name="cart_discount",
            type="MULTIVARIATE",
            default_enabled=True,
            initial_value="10_percent",
            project=10,
            multivariate_options=[
                FlagsmithMultivariateOption(
                    id=101,
                    feature=1,
                    type="unicode",
                    value="20_percent",
                    key="tier2",
                    default_percentage_allocation=0.0,
                )
            ],
        )

        fs = FlagsmithFeatureState(
            id=50,
            feature_id=1,
            feature_name="cart_discount",
            enabled=True,
            value="10_percent",
            environment_id=20,
            multivariate_allocations=[
                FlagsmithMultivariateAllocation(
                    multivariate_feature_option_id=101,
                    percentage_allocation=40.0,
                    option_key="tier2",
                    option_value="20_percent",
                )
            ],
        )

        return FlagsmithConfigurationSnapshot(
            project_id=10,
            project_name="Store",
            environment_id=20,
            environment_name="prod",
            features=[feature],
            feature_states=[fs],
            source_origin="https://api.flagsmith.com/api/v1",
            retrieved_at=datetime.now(timezone.utc),
            completeness=FlagsmithSnapshotCompleteness.COMPLETE,
        )

    def test_fingerprint_determinism_and_immutability(self) -> None:
        snap1 = self.build_test_snapshot()
        snap2 = self.build_test_snapshot()

        fp1 = compute_configuration_fingerprint(snap1)
        fp2 = compute_configuration_fingerprint(snap2)

        assert len(fp1) == 64  # SHA-256 hex string
        assert fp1 == fp2

    def test_volatile_metadata_does_not_alter_fingerprint(self) -> None:
        snap1 = self.build_test_snapshot()
        # Same configuration with different retrieval timestamp and source URL
        snap2 = FlagsmithConfigurationSnapshot(
            project_id=snap1.project_id,
            project_name=snap1.project_name,
            environment_id=snap1.environment_id,
            environment_name=snap1.environment_name,
            features=snap1.features,
            feature_states=snap1.feature_states,
            source_origin="https://different-host.com/api/v1",
            retrieved_at=datetime.now(timezone.utc) + timedelta(days=10),
            completeness=snap1.completeness,
        )

        fp1 = compute_configuration_fingerprint(snap1)
        fp2 = compute_configuration_fingerprint(snap2)
        assert fp1 == fp2

    def test_semantic_configuration_change_changes_fingerprint(self) -> None:
        snap1 = self.build_test_snapshot()

        # Change allocation percentage from 40.0 to 50.0
        modified_fs = FlagsmithFeatureState(
            id=50,
            feature_id=1,
            feature_name="cart_discount",
            enabled=True,
            value="10_percent",
            environment_id=20,
            multivariate_allocations=[
                FlagsmithMultivariateAllocation(
                    multivariate_feature_option_id=101,
                    percentage_allocation=50.0,  # Changed!
                    option_key="tier2",
                    option_value="20_percent",
                )
            ],
        )
        snap2 = FlagsmithConfigurationSnapshot(
            project_id=snap1.project_id,
            project_name=snap1.project_name,
            environment_id=snap1.environment_id,
            environment_name=snap1.environment_name,
            features=snap1.features,
            feature_states=[modified_fs],
            source_origin=snap1.source_origin,
            retrieved_at=snap1.retrieved_at,
        )

        fp1 = compute_configuration_fingerprint(snap1)
        fp2 = compute_configuration_fingerprint(snap2)
        assert fp1 != fp2

    def test_resource_retrieval_order_does_not_affect_fingerprint(self) -> None:
        feat_a = FlagsmithFeature(id=1, name="alpha_flag", type="FLAG", default_enabled=True, project=10)
        feat_b = FlagsmithFeature(id=2, name="beta_flag", type="FLAG", default_enabled=False, project=10)

        fs_a = FlagsmithFeatureState(id=10, feature_id=1, feature_name="alpha_flag", enabled=True, environment_id=20)
        fs_b = FlagsmithFeatureState(id=20, feature_id=2, feature_name="beta_flag", enabled=False, environment_id=20)

        # Snapshot with [A, B]
        snap_order_1 = FlagsmithConfigurationSnapshot(
            project_id=10,
            project_name="P",
            environment_id=20,
            environment_name="E",
            features=[feat_a, feat_b],
            feature_states=[fs_a, fs_b],
            source_origin="https://api.flagsmith.com/api/v1",
            retrieved_at=datetime.now(timezone.utc),
        )

        # Snapshot with [B, A]
        snap_order_2 = FlagsmithConfigurationSnapshot(
            project_id=10,
            project_name="P",
            environment_id=20,
            environment_name="E",
            features=[feat_b, feat_a],
            feature_states=[fs_b, fs_a],
            source_origin="https://api.flagsmith.com/api/v1",
            retrieved_at=datetime.now(timezone.utc),
        )

        fp1 = compute_configuration_fingerprint(snap_order_1)
        fp2 = compute_configuration_fingerprint(snap_order_2)
        assert fp1 == fp2


class TestFlagsmithAdapterEndToEnd:
    def create_mock_flagsmith_server(self) -> Callable[[httpx.Request], httpx.Response]:
        def handler(request: httpx.Request) -> httpx.Response:
            path = request.url.path

            if path == "/api/v1/projects/":
                return httpx.Response(status_code=200, json=[SAMPLE_PROJECT])
            elif path == f"/api/v1/projects/{SAMPLE_PROJECT['id']}/":
                return httpx.Response(status_code=200, json=SAMPLE_PROJECT)
            elif path == f"/api/v1/environments/{SAMPLE_ENVIRONMENT['api_key']}/":
                return httpx.Response(status_code=200, json=SAMPLE_ENVIRONMENT)
            elif path == f"/api/v1/projects/{SAMPLE_PROJECT['id']}/features/":
                return httpx.Response(status_code=200, json=SAMPLE_FEATURES)
            elif path == f"/api/v1/projects/{SAMPLE_PROJECT['id']}/features/301/mv-options/":
                return httpx.Response(status_code=200, json=SAMPLE_MV_OPTIONS)
            elif path == f"/api/v1/projects/{SAMPLE_PROJECT['id']}/features/302/mv-options/":
                return httpx.Response(status_code=200, json=[])
            elif path == f"/api/v1/projects/{SAMPLE_PROJECT['id']}/segments/":
                return httpx.Response(status_code=200, json=SAMPLE_SEGMENTS)
            elif path == "/api/v1/features/feature-segments/":
                feat_id = request.url.params.get("feature")
                if feat_id == "301":
                    return httpx.Response(status_code=200, json=SAMPLE_FEATURE_SEGMENTS)
                return httpx.Response(status_code=200, json=[])
            elif path == f"/api/v1/environments/{SAMPLE_ENVIRONMENT['api_key']}/featurestates/":
                return httpx.Response(
                    status_code=200,
                    json={
                        "count": 2,
                        "next": None,
                        "results": SAMPLE_FEATURE_STATES,
                    },
                )
            return httpx.Response(status_code=404, json={"detail": f"Path not found: {path}"})

        return handler

    def test_adapter_connection_test_success(self) -> None:
        handler = self.create_mock_flagsmith_server()
        client, config = make_mock_client(handler)
        adapter = FlagsmithAdapter(config, client=client)

        result = adapter.test_connection(
            project_id=SAMPLE_PROJECT["id"],
            environment_api_key=SAMPLE_ENVIRONMENT["api_key"],
        )

        assert result.success is True
        assert result.stage == "COMPLETE"
        assert result.error_type is None
        assert "production" in result.details.get("environment_name", "")

    def test_adapter_connection_test_detects_project_mismatch(self) -> None:
        handler = self.create_mock_flagsmith_server()
        client, config = make_mock_client(handler)
        adapter = FlagsmithAdapter(config, client=client)

        # Environment belongs to project 101, but we pass project 999
        result = adapter.test_connection(
            project_id=999,
            environment_api_key=SAMPLE_ENVIRONMENT["api_key"],
        )

        assert result.success is False
        assert result.stage == "PROJECT_ACCESS"
        assert result.error_type == "PROJECT_NOT_FOUND"

    def test_adapter_get_configuration_snapshot_success(self) -> None:
        handler = self.create_mock_flagsmith_server()
        client, config = make_mock_client(handler)
        adapter = FlagsmithAdapter(config, client=client)

        snapshot = adapter.get_configuration_snapshot(
            project_id=SAMPLE_PROJECT["id"],
            environment_api_key=SAMPLE_ENVIRONMENT["api_key"],
        )

        assert snapshot.project_id == SAMPLE_PROJECT["id"]
        assert snapshot.project_name == SAMPLE_PROJECT["name"]
        assert snapshot.environment_id == SAMPLE_ENVIRONMENT["id"]
        assert snapshot.environment_name == SAMPLE_ENVIRONMENT["name"]
        assert len(snapshot.features) == 2
        assert len(snapshot.feature_states) == 2
        assert len(snapshot.segments) == 1
        assert len(snapshot.feature_segments) == 1
        assert snapshot.completeness == FlagsmithSnapshotCompleteness.COMPLETE
        assert len(snapshot.fingerprint) == 64

        # Verify multivariate join
        mv_state = next(fs for fs in snapshot.feature_states if fs.feature_id == 301)
        assert len(mv_state.multivariate_allocations) == 2
        alloc_a = next(a for a in mv_state.multivariate_allocations if a.option_key == "variant_a")
        assert alloc_a.percentage_allocation == 30.0
        assert alloc_a.option_value == "treatment_a"

        # Verify feature segment join
        assert snapshot.feature_segments[0].segment_name == "beta_testers"

    def test_adapter_is_read_only_with_no_mutation_methods(self) -> None:
        adapter_attrs = dir(FlagsmithAdapter)
        client_attrs = dir(FlagsmithManagementClient)

        mutation_prefixes = ["create_", "update_", "delete_", "post_", "put_", "patch_", "publish_"]
        for attr in adapter_attrs + client_attrs:
            for prefix in mutation_prefixes:
                assert not attr.startswith(prefix), f"Prohibited mutation method found: {attr}"


class TestTargetedAuditVerification:
    """Targeted regression tests for Flagsmith adapter audit areas 1-5."""

    # ── Audit 1: V2 Version Selection ──────────────────────────────────────────

    def test_v2_unpublished_version_excluded(self) -> None:
        """Verify Condition 1: published_at IS NOT NULL (unpublished drafts excluded)."""
        normalizer = FlagsmithNormalizer()
        now = datetime.now(timezone.utc)
        t_past = (now - timedelta(days=2)).isoformat()

        # Flag with an older published version and a newer UNPUBLISHED draft
        states = [
            {
                "id": 1,
                "feature": 10,
                "environment": 1,
                "identity": None,
                "feature_segment": None,
                "live_from": t_past,
                "published_at": t_past,
                "enabled": False,
                "environment_feature_version": {
                    "uuid": "v2-published-1",
                    "published_at": t_past,
                    "published": True,
                },
            },
            {
                "id": 2,
                "feature": 10,
                "environment": 1,
                "identity": None,
                "feature_segment": None,
                "live_from": (now - timedelta(days=1)).isoformat(),
                "published_at": None,  # Draft! Not published!
                "enabled": True,
                "environment_feature_version": {
                    "uuid": "v2-draft-2",
                    "published_at": None,
                    "published": False,
                },
            },
        ]

        feature = FlagsmithFeature(
            id=10, name="audit_flag", type="FLAG", default_enabled=False, project=1
        )
        selected = normalizer.filter_and_select_latest_feature_states(
            states, use_v2_versioning=True, features_by_id={10: feature}
        )

        assert len(selected) == 1
        assert selected[0]["id"] == 1
        assert selected[0]["enabled"] is False

    def test_v2_future_scheduled_version_excluded(self) -> None:
        """Verify Condition 2: live_from <= current UTC time (future schedules excluded)."""
        normalizer = FlagsmithNormalizer()
        now = datetime.now(timezone.utc)
        t_past = (now - timedelta(days=1)).isoformat()
        t_future = (now + timedelta(days=5)).isoformat()

        states = [
            {
                "id": 1,
                "feature": 10,
                "environment": 1,
                "identity": None,
                "feature_segment": None,
                "live_from": t_past,
                "published_at": t_past,
                "enabled": False,
            },
            {
                "id": 2,
                "feature": 10,
                "environment": 1,
                "identity": None,
                "feature_segment": None,
                "live_from": t_future,  # Future live_from
                "published_at": t_past,
                "enabled": True,
            },
        ]

        feature = FlagsmithFeature(
            id=10, name="audit_flag", type="FLAG", default_enabled=False, project=1
        )
        selected = normalizer.filter_and_select_latest_feature_states(
            states, use_v2_versioning=True, features_by_id={10: feature}
        )

        assert len(selected) == 1
        assert selected[0]["id"] == 1
        assert selected[0]["enabled"] is False

    def test_v2_older_published_version_superseded(self) -> None:
        """Verify Condition 3: Latest applicable live_from wins among published versions."""
        normalizer = FlagsmithNormalizer()
        now = datetime.now(timezone.utc)
        t1 = (now - timedelta(days=10)).isoformat()
        t2 = (now - timedelta(days=2)).isoformat()  # Newer live_from

        states = [
            {
                "id": 1,
                "feature": 10,
                "environment": 1,
                "identity": None,
                "feature_segment": None,
                "live_from": t1,
                "published_at": t1,
                "enabled": False,
            },
            {
                "id": 2,
                "feature": 10,
                "environment": 1,
                "identity": None,
                "feature_segment": None,
                "live_from": t2,
                "published_at": t2,
                "enabled": True,
            },
        ]

        feature = FlagsmithFeature(
            id=10, name="audit_flag", type="FLAG", default_enabled=False, project=1
        )
        selected = normalizer.filter_and_select_latest_feature_states(
            states, use_v2_versioning=True, features_by_id={10: feature}
        )

        assert len(selected) == 1
        assert selected[0]["id"] == 2
        assert selected[0]["enabled"] is True

    def test_v2_soft_deleted_version_excluded(self) -> None:
        """Verify Condition 4: Exclusion of soft-deleted versions."""
        normalizer = FlagsmithNormalizer()
        now = datetime.now(timezone.utc)
        t1 = (now - timedelta(days=5)).isoformat()
        t2 = (now - timedelta(days=1)).isoformat()

        # Newer version is soft-deleted; normalizer must fall back to valid older version
        states = [
            {
                "id": 1,
                "feature": 10,
                "environment": 1,
                "identity": None,
                "feature_segment": None,
                "live_from": t1,
                "published_at": t1,
                "enabled": False,
                "deleted_at": None,
            },
            {
                "id": 2,
                "feature": 10,
                "environment": 1,
                "identity": None,
                "feature_segment": None,
                "live_from": t2,
                "published_at": t2,
                "enabled": True,
                "deleted_at": now.isoformat(),  # Soft deleted!
            },
        ]

        feature = FlagsmithFeature(
            id=10, name="audit_flag", type="FLAG", default_enabled=False, project=1
        )
        selected = normalizer.filter_and_select_latest_feature_states(
            states, use_v2_versioning=True, features_by_id={10: feature}
        )

        assert len(selected) == 1
        assert selected[0]["id"] == 1
        assert selected[0]["enabled"] is False

    def test_v2_multiple_applicable_versions_picks_latest(self) -> None:
        """Verify selection across multiple applicable historical versions in arbitrary order."""
        normalizer = FlagsmithNormalizer()
        now = datetime.now(timezone.utc)
        t1 = (now - timedelta(days=10)).isoformat()
        t2 = (now - timedelta(days=5)).isoformat()
        t3 = (now - timedelta(hours=1)).isoformat()  # Latest live_from <= now

        states = [
            {
                "id": 1,
                "feature": 10,
                "environment": 1,
                "identity": None,
                "feature_segment": None,
                "live_from": t2,
                "published_at": t2,
                "enabled": False,
            },
            {
                "id": 3,
                "feature": 10,
                "environment": 1,
                "identity": None,
                "feature_segment": None,
                "live_from": t3,
                "published_at": t3,
                "enabled": True,
            },
            {
                "id": 2,
                "feature": 10,
                "environment": 1,
                "identity": None,
                "feature_segment": None,
                "live_from": t1,
                "published_at": t1,
                "enabled": False,
            },
        ]

        feature = FlagsmithFeature(
            id=10, name="audit_flag", type="FLAG", default_enabled=False, project=1
        )
        selected = normalizer.filter_and_select_latest_feature_states(
            states, use_v2_versioning=True, features_by_id={10: feature}
        )

        assert len(selected) == 1
        assert selected[0]["id"] == 3
        assert selected[0]["enabled"] is True

    # ── Audit 2: Feature-State Separation ──────────────────────────────────────

    def test_ordinary_feature_states_exclude_segment_and_identity_overrides(self) -> None:
        """Verify ordinary environment feature states strictly exclude identity, segment, and deleted states."""
        normalizer = FlagsmithNormalizer()
        now = datetime.now(timezone.utc).isoformat()

        raw_states = [
            # 1. Valid base environment state
            {
                "id": 100,
                "feature": 50,
                "environment": 1,
                "identity": None,
                "feature_segment": None,
                "enabled": True,
                "live_from": now,
            },
            # 2. Segment override state (feature_segment != None)
            {
                "id": 101,
                "feature": 50,
                "environment": 1,
                "identity": None,
                "feature_segment": 777,
                "enabled": False,
                "live_from": now,
            },
            # 3. Identity override state (identity != None)
            {
                "id": 102,
                "feature": 50,
                "environment": 1,
                "identity": 888,
                "feature_segment": None,
                "enabled": False,
                "live_from": now,
            },
            # 4. Soft-deleted state
            {
                "id": 103,
                "feature": 50,
                "environment": 1,
                "identity": None,
                "feature_segment": None,
                "enabled": False,
                "deleted_at": now,
                "live_from": now,
            },
        ]

        feature = FlagsmithFeature(
            id=50, name="separated_flag", type="FLAG", default_enabled=False, project=1
        )
        normalized = normalizer.normalize_feature_states(
            raw_states,
            use_v2_versioning=False,
            features_by_id={50: feature},
        )

        # Only the base environment state must be normalized
        assert len(normalized) == 1
        assert normalized[0].id == 100
        assert normalized[0].feature_segment_id is None
        assert normalized[0].enabled is True

    # ── Audit 3: Pagination & Completeness ─────────────────────────────────────

    def test_pagination_exceeding_max_total_results_raises_error(self) -> None:
        """Verify that exceeding max_total_results raises FlagsmithPaginationError."""
        def handler(request: httpx.Request) -> httpx.Response:
            page = request.url.params.get("page")
            if page is None or page == "1":
                return httpx.Response(
                    status_code=200,
                    json={
                        "count": 12,
                        "next": "https://api.flagsmith.com/api/v1/projects/?page=2",
                        "results": [{"id": i} for i in range(1, 7)],
                    },
                )
            elif page == "2":
                return httpx.Response(
                    status_code=200,
                    json={
                        "count": 12,
                        "next": None,
                        "results": [{"id": i} for i in range(7, 13)],
                    },
                )
            return httpx.Response(status_code=404)

        # Config with max_total_results=10, but total items = 12
        config = FlagsmithIntegrationConfig(
            api_url="https://api.flagsmith.com/api/v1",
            master_api_key="valid_master_api_key_12345",
            max_total_results=10,
        )
        transport = httpx.MockTransport(handler)
        http_client = httpx.Client(transport=transport)
        client = FlagsmithManagementClient(config, http_client=http_client)

        with pytest.raises(FlagsmithPaginationError) as exc_info:
            client.get_projects()
        assert "exceeded maximum total result limit" in exc_info.value.message.lower()

    def test_pagination_failure_halfway_does_not_return_partial_results(self) -> None:
        """Verify that a failure on page 2 raises an error and does not return page 1 partial data."""
        def handler(request: httpx.Request) -> httpx.Response:
            page = request.url.params.get("page")
            if page is None or page == "1":
                return httpx.Response(
                    status_code=200,
                    json={
                        "count": 10,
                        "next": "https://api.flagsmith.com/api/v1/projects/?page=2",
                        "results": [{"id": 1}, {"id": 2}],
                    },
                )
            elif page == "2":
                # Server error on second page
                return httpx.Response(status_code=500, json={"error": "Internal server crash"})
            return httpx.Response(status_code=404)

        client, _ = make_mock_client(handler)

        with pytest.raises(FlagsmithServerError):
            client.get_projects()

    def test_failed_request_does_not_return_empty_list(self) -> None:
        """Verify that failed API calls raise typed errors rather than silently returning []."""
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(status_code=404, json={"detail": "Not found"})

        client, _ = make_mock_client(handler)
        with pytest.raises(FlagsmithNotFoundError):
            client.get_projects()

    # ── Audit 4: SSRF & Redirect Security ──────────────────────────────────────

    def test_ssrf_ipv4_mapped_ipv6_addresses_blocked(self) -> None:
        """Verify that IPv4-mapped IPv6 representations of loopback, private, and metadata are blocked."""
        restricted_ipv6_mapped = [
            "https://[::ffff:127.0.0.1]/api/v1",
            "https://[::ffff:169.254.169.254]/api/v1",
            "https://[::ffff:10.0.0.1]/api/v1",
            "https://[::ffff:192.168.1.1]/api/v1",
            "https://[::ffff:172.16.0.1]/api/v1",
        ]
        for url in restricted_ipv6_mapped:
            with pytest.raises(FlagsmithSSRFError):
                validate_url_target(url)

    def test_ssrf_ipv6_private_and_link_local_ranges_blocked(self) -> None:
        """Verify that IPv6 unique local (fc00::/7) and link-local (fe80::/10) are blocked."""
        restricted_ipv6 = [
            "https://[fd12:3456:789a:1::1]/api/v1",  # fc00::/7 ULA
            "https://[fe80::1]/api/v1",              # fe80::/10 link-local
            "https://[::1]/api/v1",                  # IPv6 loopback
        ]
        for url in restricted_ipv6:
            with pytest.raises(FlagsmithSSRFError):
                validate_url_target(url)

    def test_redirect_origin_validation_cross_origin_blocked(self) -> None:
        """Verify redirect origin isolation blocks redirection to other hosts, ports, and schemes."""
        # Redirection to external domain
        def handler_cross_host(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                status_code=302,
                headers={"Location": "https://malicious-site.com/api/v1/projects/"},
            )

        client, _ = make_mock_client(handler_cross_host)
        with pytest.raises(FlagsmithSSRFError) as exc:
            client.get_projects()
        assert "untrusted origin" in exc.value.message.lower()

        # Redirection to different port on same host
        def handler_diff_port(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                status_code=302,
                headers={"Location": "https://api.flagsmith.com:8443/api/v1/projects/"},
            )

        client_port, _ = make_mock_client(handler_diff_port)
        with pytest.raises(FlagsmithSSRFError) as exc:
            client_port.get_projects()
        assert "untrusted origin" in exc.value.message.lower()

    # ── Audit 5: Fingerprint Correctness & Trust Verification ──────────────────

    def test_snapshot_is_trusted_property(self) -> None:
        """Verify snapshot is_trusted property reflects completeness and absence of issues."""
        now = datetime.now(timezone.utc)
        origin = "https://api.flagsmith.com/api/v1"

        # 1. Complete, non-empty, fingerprinted with no issues -> Trusted
        trusted_snap = FlagsmithConfigurationSnapshot(
            project_id=1,
            project_name="P",
            environment_id=2,
            environment_name="E",
            features=[FlagsmithFeature(id=1, name="checkout_v2", project=1)],
            feature_states=[
                FlagsmithFeatureState(
                    id=1,
                    feature_id=1,
                    feature_name="checkout_v2",
                    enabled=True,
                    environment_id=2,
                )
            ],
            source_origin=origin,
            retrieved_at=now,
            completeness=FlagsmithSnapshotCompleteness.COMPLETE,
            issues=[],
            fingerprint="sha256:abc123",
        )
        assert trusted_snap.is_trusted is True

        # 1b. Complete but empty (no features/state/fingerprint) -> Untrusted
        empty_complete_snap = FlagsmithConfigurationSnapshot(
            project_id=1,
            project_name="P",
            environment_id=2,
            environment_name="E",
            features=[],
            feature_states=[],
            source_origin=origin,
            retrieved_at=now,
            completeness=FlagsmithSnapshotCompleteness.COMPLETE,
            issues=[],
        )
        assert empty_complete_snap.is_trusted is False

        # 2. Partial -> Untrusted
        partial_snap = FlagsmithConfigurationSnapshot(
            project_id=1,
            project_name="P",
            environment_id=2,
            environment_name="E",
            features=[],
            feature_states=[],
            source_origin=origin,
            retrieved_at=now,
            completeness=FlagsmithSnapshotCompleteness.PARTIAL,
            issues=["Some warning"],
        )
        assert partial_snap.is_trusted is False

        # 3. Unsupported -> Untrusted
        unsupported_snap = FlagsmithConfigurationSnapshot(
            project_id=1,
            project_name="P",
            environment_id=2,
            environment_name="E",
            features=[],
            feature_states=[],
            source_origin=origin,
            retrieved_at=now,
            completeness=FlagsmithSnapshotCompleteness.UNSUPPORTED,
            issues=["Unsupported operator"],
        )
        assert unsupported_snap.is_trusted is False

        # 4. Complete but with recorded issues -> Untrusted
        complete_with_issues = FlagsmithConfigurationSnapshot(
            project_id=1,
            project_name="P",
            environment_id=2,
            environment_name="E",
            features=[],
            feature_states=[],
            source_origin=origin,
            retrieved_at=now,
            completeness=FlagsmithSnapshotCompleteness.COMPLETE,
            issues=["Minor issue recorded"],
        )
        assert complete_with_issues.is_trusted is False

    def test_segment_targeting_condition_change_changes_fingerprint(self) -> None:
        """Verify changing segment targeting operator, property, or value alters the fingerprint."""
        now = datetime.now(timezone.utc)
        origin = "https://api.flagsmith.com/api/v1"

        base_rule = FlagsmithSegmentRule(
            type="ALL",
            conditions=[
                FlagsmithSegmentCondition(operator="EQUAL", property="tier", value="premium")
            ],
            rules=[],
        )
        seg1 = FlagsmithSegment(id=1, name="vip", project=1, rules=[base_rule])

        snap_base = FlagsmithConfigurationSnapshot(
            project_id=1,
            project_name="P",
            environment_id=2,
            environment_name="E",
            features=[],
            feature_states=[],
            segments=[seg1],
            source_origin=origin,
            retrieved_at=now,
        )
        fp_base = compute_configuration_fingerprint(snap_base)

        # Alter operator
        rule_op = FlagsmithSegmentRule(
            type="ALL",
            conditions=[
                FlagsmithSegmentCondition(operator="NOT_EQUAL", property="tier", value="premium")
            ],
            rules=[],
        )
        snap_op = FlagsmithConfigurationSnapshot(
            project_id=1,
            project_name="P",
            environment_id=2,
            environment_name="E",
            features=[],
            feature_states=[],
            segments=[FlagsmithSegment(id=1, name="vip", project=1, rules=[rule_op])],
            source_origin=origin,
            retrieved_at=now,
        )
        assert compute_configuration_fingerprint(snap_op) != fp_base

        # Alter property
        rule_prop = FlagsmithSegmentRule(
            type="ALL",
            conditions=[
                FlagsmithSegmentCondition(operator="EQUAL", property="country", value="premium")
            ],
            rules=[],
        )
        snap_prop = FlagsmithConfigurationSnapshot(
            project_id=1,
            project_name="P",
            environment_id=2,
            environment_name="E",
            features=[],
            feature_states=[],
            segments=[FlagsmithSegment(id=1, name="vip", project=1, rules=[rule_prop])],
            source_origin=origin,
            retrieved_at=now,
        )
        assert compute_configuration_fingerprint(snap_prop) != fp_base

        # Alter value
        rule_val = FlagsmithSegmentRule(
            type="ALL",
            conditions=[
                FlagsmithSegmentCondition(operator="EQUAL", property="tier", value="standard")
            ],
            rules=[],
        )
        snap_val = FlagsmithConfigurationSnapshot(
            project_id=1,
            project_name="P",
            environment_id=2,
            environment_name="E",
            features=[],
            feature_states=[],
            segments=[FlagsmithSegment(id=1, name="vip", project=1, rules=[rule_val])],
            source_origin=origin,
            retrieved_at=now,
        )
        assert compute_configuration_fingerprint(snap_val) != fp_base

    def test_description_and_uuid_metadata_exclusion_from_fingerprint(self) -> None:
        """Verify non-evaluation metadata (descriptions, version UUIDs) do not affect fingerprint."""
        now = datetime.now(timezone.utc)
        origin = "https://api.flagsmith.com/api/v1"

        feat1 = FlagsmithFeature(
            id=1, name="flag_1", type="FLAG", default_enabled=True, project=1, description="Original description"
        )
        fs1 = FlagsmithFeatureState(
            id=10, feature_id=1, feature_name="flag_1", enabled=True, environment_id=2, version_uuid="uuid-v1-abc"
        )
        seg1 = FlagsmithSegment(
            id=100, name="seg_1", project=1, description="Original segment desc", rules=[]
        )

        snap1 = FlagsmithConfigurationSnapshot(
            project_id=1,
            project_name="P",
            environment_id=2,
            environment_name="E",
            features=[feat1],
            feature_states=[fs1],
            segments=[seg1],
            source_origin=origin,
            retrieved_at=now,
        )

        feat2 = FlagsmithFeature(
            id=1, name="flag_1", type="FLAG", default_enabled=True, project=1, description="COMPLETELY DIFFERENT DESC"
        )
        fs2 = FlagsmithFeatureState(
            id=10, feature_id=1, feature_name="flag_1", enabled=True, environment_id=2, version_uuid="uuid-v2-xyz-999"
        )
        seg2 = FlagsmithSegment(
            id=100, name="seg_1", project=1, description="MODIFIED SEGMENT DESC", rules=[]
        )

        snap2 = FlagsmithConfigurationSnapshot(
            project_id=1,
            project_name="P",
            environment_id=2,
            environment_name="E",
            features=[feat2],
            feature_states=[fs2],
            segments=[seg2],
            source_origin=origin,
            retrieved_at=now,
        )

        fp1 = compute_configuration_fingerprint(snap1)
        fp2 = compute_configuration_fingerprint(snap2)
        assert fp1 == fp2, "Non-evaluation metadata (description/UUID) must not alter the fingerprint"


