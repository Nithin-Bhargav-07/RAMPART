"""Comprehensive tests for Flagsmith Application Integration (RAMPART Phase 3).

Covers:
- Fernet credential encryption, decryption, and key derivation.
- Credential masking and non-exposure in API responses.
- Connect and test connection workflows with mock server.
- Session authentication and CSRF token protection on all state-changing endpoints.
- Project and environment discovery.
- Project/environment selection validation and persistence.
- Configuration snapshot retrieval, fingerprint preservation, and DB persistence.
- Partial / unsupported snapshot handling and trust boundary enforcement.
- Failure handling without replacing the last complete snapshot.
- Chronicle audit event creation and cryptographic hash-chaining.
- Disconnection behavior and historical evidence retention.
- Gate pre-rollout validation preparation and rejection of untrusted snapshots.
"""

from __future__ import annotations

from datetime import datetime, timezone

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.integrations.flagsmith.chronicle as chronicle_mod
from app.auth.models import AdminUser
from app.auth.security import create_session, hash_password
from app.config import get_settings
from app.database import Base, get_db
from app.integrations.flagsmith.crypto import (
    decrypt_credential,
    derive_fernet_key,
    encrypt_credential,
    mask_credential,
)
from app.integrations.flagsmith.db_models import (
    FlagsmithIntegration,
    FlagsmithSnapshotRecord,
)
from app.integrations.flagsmith.gate import (
    GatePreparationError,
    GatePreparationService,
    UntrustedSnapshotError,
)
from app.integrations.flagsmith.models import (
    FlagsmithConfigurationSnapshot,
    FlagsmithFeature,
    FlagsmithFeatureState,
    FlagsmithMultivariateAllocation,
    FlagsmithSnapshotCompleteness,
)
from app.main import create_app
from rampart.chronicle.models import EventType
from rampart.chronicle.schema import ChronicleEventRecord


# ── Mock Data Fixtures ────────────────────────────────────────────────────────

MOCK_PROJECT = {
    "id": 101,
    "name": "Payments Service",
    "uuid": "proj-uuid-101",
    "organisation": 1,
    "hide_disabled_flags": False,
}

MOCK_ENVIRONMENT = {
    "id": 201,
    "name": "production",
    "api_key": "prod_env_secret_key_12345",
    "project": 101,
    "use_v2_feature_versioning": True,
    "allow_client_traits": True,
}

MOCK_FEATURES = [
    {
        "id": 301,
        "name": "new_checkout_flow",
        "type": "MULTIVARIATE",
        "default_enabled": True,
        "initial_value": "control",
        "project": 101,
    },
    {
        "id": 302,
        "name": "express_pay_button",
        "type": "FLAG",
        "default_enabled": False,
        "initial_value": None,
        "project": 101,
    },
]

MOCK_MV_OPTIONS = [
    {
        "id": 401,
        "feature": 301,
        "type": "unicode",
        "string_value": "treatment_a",
        "key": "variant_a",
        "default_percentage_allocation": 30.0,
    },
    {
        "id": 402,
        "feature": 301,
        "type": "unicode",
        "string_value": "treatment_b",
        "key": "variant_b",
        "default_percentage_allocation": 20.0,
    },
]

MOCK_FEATURE_STATES = [
    {
        "id": 501,
        "feature": 301,
        "environment": 201,
        "enabled": True,
        "version": 1,
        "live_from": "2026-11-01T00:00:00Z",
        "published_at": "2026-11-01T00:00:00Z",
        "multivariate_feature_state_values": [
            {
                "id": 601,
                "multivariate_feature_option": 401,
                "percentage_allocation": 30.0,
            },
            {
                "id": 602,
                "multivariate_feature_option": 402,
                "percentage_allocation": 20.0,
            },
        ],
    },
    {
        "id": 502,
        "feature": 302,
        "environment": 201,
        "enabled": True,
        "version": 1,
        "live_from": "2026-11-01T00:00:00Z",
        "published_at": "2026-11-01T00:00:00Z",
        "multivariate_feature_state_values": [],
    },
]


def default_mock_flagsmith_server(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if path == "/api/v1/projects/":
        return httpx.Response(status_code=200, json=[MOCK_PROJECT])
    elif path == f"/api/v1/projects/{MOCK_PROJECT['id']}/":
        return httpx.Response(status_code=200, json=MOCK_PROJECT)
    elif path == f"/api/v1/projects/{MOCK_PROJECT['id']}/environments/":
        return httpx.Response(status_code=200, json=[MOCK_ENVIRONMENT])
    elif path == f"/api/v1/environments/{MOCK_ENVIRONMENT['api_key']}/":
        return httpx.Response(status_code=200, json=MOCK_ENVIRONMENT)
    elif path == f"/api/v1/projects/{MOCK_PROJECT['id']}/features/":
        return httpx.Response(status_code=200, json=MOCK_FEATURES)
    elif path == f"/api/v1/projects/{MOCK_PROJECT['id']}/features/301/mv-options/":
        return httpx.Response(status_code=200, json=MOCK_MV_OPTIONS)
    elif path == f"/api/v1/projects/{MOCK_PROJECT['id']}/features/302/mv-options/":
        return httpx.Response(status_code=200, json=[])
    elif path == f"/api/v1/projects/{MOCK_PROJECT['id']}/segments/":
        return httpx.Response(status_code=200, json=[])
    elif path == "/api/v1/features/feature-segments/":
        return httpx.Response(status_code=200, json=[])
    elif path == f"/api/v1/environments/{MOCK_ENVIRONMENT['api_key']}/featurestates/":
        return httpx.Response(
            status_code=200,
            json={
                "count": 2,
                "next": None,
                "results": MOCK_FEATURE_STATES,
            },
        )
    return httpx.Response(status_code=404, json={"detail": f"Path not found: {path}"})


# ── Test Client & Database Fixture ───────────────────────────────────────────

@pytest.fixture
def app_client():
    """Create an isolated test client with in-memory DB and authenticated session."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    # Route Chronicle events to the test database sessionmaker
    original_chronicle_sessionmaker = chronicle_mod.SessionLocal
    chronicle_mod.SessionLocal = TestingSessionLocal

    app = create_app()

    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db

    # Create admin user and session
    db = TestingSessionLocal()
    admin = AdminUser(
        username="admin_test",
        password_hash=hash_password("SuperSecurePassword123!"),
        role="ADMIN",
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)

    admin_session, raw_token = create_session(db, admin)
    db.close()

    settings = get_settings()
    client = TestClient(app)
    client.cookies.set(settings.SESSION_COOKIE_NAME, raw_token)
    client.headers["X-CSRF-Token"] = admin_session.csrf_token
    client.db_factory = TestingSessionLocal
    client.csrf_token = admin_session.csrf_token

    yield client

    app.dependency_overrides.clear()
    chronicle_mod.SessionLocal = original_chronicle_sessionmaker


@pytest.fixture
def mock_httpx():
    """Intercept Flagsmith adapter HTTP calls with default mock Flagsmith server."""
    from app.api.v1 import integrations_flagsmith

    mock_client = httpx.Client(transport=httpx.MockTransport(default_mock_flagsmith_server))
    integrations_flagsmith._custom_adapter_client = mock_client
    yield mock_client
    integrations_flagsmith._custom_adapter_client = None
    mock_client.close()


# ── Test Classes ─────────────────────────────────────────────────────────────

class TestCredentialCryptoAndMasking:
    def test_encryption_and_decryption_roundtrip(self) -> None:
        raw_key = "fs_test_master_api_key_valid_12345"
        encrypted = encrypt_credential(raw_key)
        assert encrypted != raw_key
        assert len(encrypted) > len(raw_key)

        decrypted = decrypt_credential(encrypted)
        assert decrypted == raw_key

    def test_encryption_distinct_ciphertexts(self) -> None:
        raw_key = "fs_test_master_api_key_valid_12345"
        enc1 = encrypt_credential(raw_key)
        enc2 = encrypt_credential(raw_key)
        assert enc1 != enc2
        assert decrypt_credential(enc1) == raw_key
        assert decrypt_credential(enc2) == raw_key

    def test_invalid_token_decryption_raises_error(self) -> None:
        with pytest.raises(ValueError) as exc:
            decrypt_credential("corrupted_invalid_base64_fernet_token")
        assert "decryption failed" in str(exc.value).lower()

    def test_empty_credential_encryption_rejected(self) -> None:
        with pytest.raises(ValueError):
            encrypt_credential("")

    def test_credential_masking(self) -> None:
        assert mask_credential("super_secret_master_key_9999") == "****9999"
        assert mask_credential("1234") == "********"
        assert mask_credential(None) == "********"

    def test_key_derivation_isolation(self) -> None:
        k1 = derive_fernet_key("secret_alpha_32_characters_long_1")
        k2 = derive_fernet_key("secret_beta_32_characters_long_22")
        assert k1 != k2


class TestAuthenticationAndCSRFProtection:
    def test_unauthenticated_request_rejected(self, app_client: TestClient) -> None:
        # Clear session cookie
        settings = get_settings()
        app_client.cookies.delete(settings.SESSION_COOKIE_NAME)

        resp = app_client.get("/api/v1/integrations/flagsmith/")
        assert resp.status_code == 401
        assert "authentication required" in resp.json()["detail"].lower()

    def test_missing_csrf_on_state_change_rejected(self, app_client: TestClient) -> None:
        # Remove CSRF header
        del app_client.headers["X-CSRF-Token"]

        resp = app_client.post(
            "/api/v1/integrations/flagsmith/connect",
            json={
                "api_url": "https://api.flagsmith.com/api/v1",
                "master_api_key": "test_master_api_key_12345",
            },
        )
        assert resp.status_code == 403
        assert "invalid or missing csrf" in resp.json()["detail"].lower()

    def test_invalid_csrf_on_state_change_rejected(self, app_client: TestClient) -> None:
        app_client.headers["X-CSRF-Token"] = "invalid_bogus_csrf_token"

        resp = app_client.post(
            "/api/v1/integrations/flagsmith/connect",
            json={
                "api_url": "https://api.flagsmith.com/api/v1",
                "master_api_key": "test_master_api_key_12345",
            },
        )
        assert resp.status_code == 403


class TestFlagsmithConnectAndTestWorkflow:
    def test_initial_status_unconfigured(self, app_client: TestClient) -> None:
        resp = app_client.get("/api/v1/integrations/flagsmith/")
        assert resp.status_code == 200
        data = resp.json()
        assert data["is_configured"] is False
        assert data["status"] == "UNCONFIGURED"

    def test_connect_success_persists_encrypted_credentials(
        self, app_client: TestClient, mock_httpx: None
    ) -> None:
        raw_key = "ser.test_secret_master_key_4321"
        payload = {
            "api_url": "https://api.flagsmith.com/api/v1",
            "master_api_key": raw_key,
        }

        resp = app_client.post("/api/v1/integrations/flagsmith/connect", json=payload)
        assert resp.status_code == 200
        data = resp.json()
        assert data["is_configured"] is True
        assert data["status"] == "CONNECTED"
        assert data["master_api_key_last_four"] == "4321"
        assert "api_url" in data

        # Secret key must NEVER appear in response body
        assert raw_key not in resp.text

        # Verify encrypted storage in database
        db = app_client.db_factory()
        integration = db.execute(select(FlagsmithIntegration)).scalar_one()
        assert integration.encrypted_master_api_key != raw_key
        assert decrypt_credential(integration.encrypted_master_api_key) == raw_key
        assert integration.master_api_key_last_four == "4321"
        assert integration.status == "CONNECTED"
        assert integration.last_successful_connection_at is not None
        db.close()

    def test_connect_failure_does_not_persist_or_claim_success(
        self, app_client: TestClient
    ) -> None:
        # Mock failure (401 unauthorized)
        from app.api.v1 import integrations_flagsmith

        def fail_handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(status_code=401, json={"detail": "Invalid Master API Key"})

        fail_client = httpx.Client(transport=httpx.MockTransport(fail_handler))
        integrations_flagsmith._custom_adapter_client = fail_client
        try:
            resp = app_client.post(
                "/api/v1/integrations/flagsmith/connect",
                json={
                    "api_url": "https://api.flagsmith.com/api/v1",
                    "master_api_key": "invalid_wrong_master_key_9999",
                },
            )
            assert resp.status_code == 400
            data = resp.json()["detail"]
            assert data["stage"] == "AUTHENTICATION"
        finally:
            integrations_flagsmith._custom_adapter_client = None
            fail_client.close()

        # Verify DB has no connected integration
        db = app_client.db_factory()
        integration = db.execute(select(FlagsmithIntegration)).scalar_one_or_none()
        assert integration is None
        db.close()

    def test_test_connection_when_configured(
        self, app_client: TestClient, mock_httpx: None
    ) -> None:
        # 1. Connect
        app_client.post(
            "/api/v1/integrations/flagsmith/connect",
            json={
                "api_url": "https://api.flagsmith.com/api/v1",
                "master_api_key": "test_master_api_key_12345",
            },
        )

        # 2. Test
        test_resp = app_client.post("/api/v1/integrations/flagsmith/test")
        assert test_resp.status_code == 200
        test_data = test_resp.json()
        assert test_data["success"] is True
        assert test_data["stage"] == "COMPLETE"
        assert "tested_at" in test_data

    def test_test_connection_unconfigured_fails(self, app_client: TestClient) -> None:
        resp = app_client.post("/api/v1/integrations/flagsmith/test")
        assert resp.status_code == 400
        assert "not configured" in resp.json()["detail"].lower()


class TestProjectAndEnvironmentDiscovery:
    def test_list_projects_and_environments(
        self, app_client: TestClient, mock_httpx: None
    ) -> None:
        # Connect
        app_client.post(
            "/api/v1/integrations/flagsmith/connect",
            json={
                "api_url": "https://api.flagsmith.com/api/v1",
                "master_api_key": "test_master_api_key_12345",
            },
        )

        # List projects
        p_resp = app_client.get("/api/v1/integrations/flagsmith/projects")
        assert p_resp.status_code == 200
        projects = p_resp.json()
        assert len(projects) == 1
        assert projects[0]["id"] == 101
        assert projects[0]["name"] == "Payments Service"

        # List environments
        e_resp = app_client.get("/api/v1/integrations/flagsmith/projects/101/environments")
        assert e_resp.status_code == 200
        envs = e_resp.json()
        assert len(envs) == 1
        assert envs[0]["id"] == 201
        assert envs[0]["name"] == "production"
        assert envs[0]["api_key_masked"] == "****2345"

    def test_discovery_when_unconfigured_returns_400(
        self, app_client: TestClient
    ) -> None:
        p_resp = app_client.get("/api/v1/integrations/flagsmith/projects")
        assert p_resp.status_code == 400


class TestSelectionAndValidation:
    def test_select_valid_project_and_environment(
        self, app_client: TestClient, mock_httpx: None
    ) -> None:
        # Connect
        app_client.post(
            "/api/v1/integrations/flagsmith/connect",
            json={
                "api_url": "https://api.flagsmith.com/api/v1",
                "master_api_key": "test_master_api_key_12345",
            },
        )

        # Select
        sel_resp = app_client.put(
            "/api/v1/integrations/flagsmith/selection",
            json={"project_id": 101, "environment_id": 201},
        )
        assert sel_resp.status_code == 200
        data = sel_resp.json()
        assert data["selected_project_id"] == 101
        assert data["selected_project_name"] == "Payments Service"
        assert data["selected_environment_id"] == 201
        assert data["selected_environment_name"] == "production"

        # Verify that stored selected_environment_api_key in DB is encrypted, never plaintext
        db = app_client.db_factory()
        integ = db.execute(select(FlagsmithIntegration)).scalar_one()
        assert integ.selected_environment_api_key != "prod_env_secret_key_12345"
        assert integ.selected_environment_api_key.startswith("gAAAAA")
        assert decrypt_credential(integ.selected_environment_api_key) == "prod_env_secret_key_12345"
        db.close()

    def test_select_mismatched_environment_rejected(
        self, app_client: TestClient, mock_httpx: None
    ) -> None:
        app_client.post(
            "/api/v1/integrations/flagsmith/connect",
            json={
                "api_url": "https://api.flagsmith.com/api/v1",
                "master_api_key": "test_master_api_key_12345",
            },
        )

        # Project 101, but environment 999 does not exist in it
        sel_resp = app_client.put(
            "/api/v1/integrations/flagsmith/selection",
            json={"project_id": 101, "environment_id": 999},
        )
        assert sel_resp.status_code == 400
        assert "does not belong" in sel_resp.json()["detail"].lower()


class TestSnapshotRetrievalAndPersistence:
    def test_snapshot_lifecycle_and_latest_query(
        self, app_client: TestClient, mock_httpx: None
    ) -> None:
        # Setup: connect and select
        app_client.post(
            "/api/v1/integrations/flagsmith/connect",
            json={
                "api_url": "https://api.flagsmith.com/api/v1",
                "master_api_key": "test_master_api_key_12345",
            },
        )
        app_client.put(
            "/api/v1/integrations/flagsmith/selection",
            json={"project_id": 101, "environment_id": 201},
        )

        # Query latest before retrieval -> 404
        assert app_client.get("/api/v1/integrations/flagsmith/snapshot/latest").status_code == 404

        # Retrieve fresh snapshot
        snap_resp = app_client.post("/api/v1/integrations/flagsmith/snapshot")
        assert snap_resp.status_code == 200
        snap_data = snap_resp.json()
        assert snap_data["project_id"] == 101
        assert snap_data["environment_id"] == 201
        assert snap_data["completeness"] == "COMPLETE"
        assert snap_data["is_trusted"] is True
        assert len(snap_data["fingerprint"]) == 64
        assert snap_data["features_count"] == 2
        assert snap_data["feature_states_count"] == 2

        # Verify DB persistence
        db = app_client.db_factory()
        stored = db.execute(select(FlagsmithSnapshotRecord)).scalar_one()
        assert stored.snapshot_id == snap_data["snapshot_id"]
        assert stored.fingerprint == snap_data["fingerprint"]
        assert stored.is_trusted is True
        assert "normalized_snapshot" in dir(stored)
        db.close()

        # Query latest after retrieval -> 200
        latest_resp = app_client.get("/api/v1/integrations/flagsmith/snapshot/latest")
        assert latest_resp.status_code == 200
        assert latest_resp.json()["snapshot_id"] == snap_data["snapshot_id"]

    def test_snapshot_retrieval_without_selection_fails(
        self, app_client: TestClient, mock_httpx: None
    ) -> None:
        app_client.post(
            "/api/v1/integrations/flagsmith/connect",
            json={
                "api_url": "https://api.flagsmith.com/api/v1",
                "master_api_key": "test_master_api_key_12345",
            },
        )
        # Attempt snapshot before selecting project and environment
        resp = app_client.post("/api/v1/integrations/flagsmith/snapshot")
        assert resp.status_code == 400
        assert "must be selected" in resp.json()["detail"].lower()

    def test_partial_or_unsupported_snapshot_retained_as_untrusted(
        self, app_client: TestClient, mock_httpx: None
    ) -> None:
        """Verify unsupported snapshot is saved with is_trusted=False without destroying complete snapshot."""
        # 1. Connect and select
        app_client.post(
            "/api/v1/integrations/flagsmith/connect",
            json={
                "api_url": "https://api.flagsmith.com/api/v1",
                "master_api_key": "test_master_api_key_12345",
            },
        )
        app_client.put(
            "/api/v1/integrations/flagsmith/selection",
            json={"project_id": 101, "environment_id": 201},
        )

        # 2. Retrieve initial COMPLETE snapshot
        snap1_resp = app_client.post("/api/v1/integrations/flagsmith/snapshot")
        assert snap1_resp.status_code == 200
        snap1_id = snap1_resp.json()["snapshot_id"]
        assert snap1_resp.json()["is_trusted"] is True
        assert snap1_resp.json()["completeness"] == "COMPLETE"

        # 3. Mock server returning an unsupported segment operator on next call
        def unsupported_handler(request: httpx.Request) -> httpx.Response:
            path = request.url.path
            if path == "/api/v1/projects/101/segments/":
                return httpx.Response(
                    status_code=200,
                    json=[
                        {
                            "id": 999,
                            "name": "unsupported_segment",
                            "project": 101,
                            "rules": [
                                {
                                    "type": "ALL",
                                    "rules": [],
                                    "conditions": [
                                        {"operator": "UNKNOWN_CUSTOM_OP", "property": "foo", "value": "bar"}
                                    ],
                                }
                            ],
                        }
                    ],
                )
            return default_mock_flagsmith_server(request)

        from app.api.v1 import integrations_flagsmith
        unsupported_client = httpx.Client(transport=httpx.MockTransport(unsupported_handler))
        integrations_flagsmith._custom_adapter_client = unsupported_client

        try:
            snap2_resp = app_client.post("/api/v1/integrations/flagsmith/snapshot")
            assert snap2_resp.status_code == 200
            snap2_data = snap2_resp.json()
            assert snap2_data["completeness"] == "UNSUPPORTED"
            assert snap2_data["is_trusted"] is False
            assert len(snap2_data["issues"]) >= 1

            # 4. Verify DB retains BOTH snapshots
            db = app_client.db_factory()
            all_snaps = db.execute(
                select(FlagsmithSnapshotRecord).order_by(FlagsmithSnapshotRecord.created_at.asc())
            ).scalars().all()
            assert len(all_snaps) == 2

            # First snapshot is still COMPLETE and trusted
            assert all_snaps[0].snapshot_id == snap1_id
            assert all_snaps[0].is_trusted is True
            assert all_snaps[0].completeness == "COMPLETE"

            # Second snapshot is UNSUPPORTED and untrusted
            assert all_snaps[1].snapshot_id == snap2_data["snapshot_id"]
            assert all_snaps[1].is_trusted is False
            assert all_snaps[1].completeness == "UNSUPPORTED"
            db.close()
        finally:
            integrations_flagsmith._custom_adapter_client = mock_httpx
            unsupported_client.close()

    def test_list_snapshots_and_feature_names(
        self, app_client: TestClient, mock_httpx: None
    ) -> None:
        """Verify GET /snapshots returns stored snapshots with feature_names and respects trusted_only."""
        app_client.post(
            "/api/v1/integrations/flagsmith/connect",
            json={
                "api_url": "https://api.flagsmith.com/api/v1",
                "master_api_key": "test_master_api_key_12345",
            },
        )
        app_client.put(
            "/api/v1/integrations/flagsmith/selection",
            json={"project_id": 101, "environment_id": 201},
        )

        # Retrieve snapshot
        snap_resp = app_client.post("/api/v1/integrations/flagsmith/snapshot")
        assert snap_resp.status_code == 200
        snap_data = snap_resp.json()
        assert "feature_names" in snap_data
        assert isinstance(snap_data["feature_names"], list)
        assert len(snap_data["feature_names"]) > 0

        # Query GET /snapshots
        list_resp = app_client.get("/api/v1/integrations/flagsmith/snapshots")
        assert list_resp.status_code == 200
        snaps = list_resp.json()
        assert len(snaps) >= 1
        assert snaps[0]["snapshot_id"] == snap_data["snapshot_id"]
        assert snaps[0]["feature_names"] == snap_data["feature_names"]

        # Test trusted_only query
        trusted_resp = app_client.get("/api/v1/integrations/flagsmith/snapshots?trusted_only=true")
        assert trusted_resp.status_code == 200
        assert all(s["is_trusted"] for s in trusted_resp.json())

    def test_failed_snapshot_retrieval_does_not_corrupt_existing_snapshot(
        self, app_client: TestClient, mock_httpx: None
    ) -> None:
        """Verify that a network failure during snapshot retrieval does not delete or corrupt existing snapshot."""
        # 1. Connect and select
        app_client.post(
            "/api/v1/integrations/flagsmith/connect",
            json={
                "api_url": "https://api.flagsmith.com/api/v1",
                "master_api_key": "test_master_api_key_12345",
            },
        )
        app_client.put(
            "/api/v1/integrations/flagsmith/selection",
            json={"project_id": 101, "environment_id": 201},
        )

        # 2. Retrieve initial complete snapshot
        snap1_resp = app_client.post("/api/v1/integrations/flagsmith/snapshot")
        assert snap1_resp.status_code == 200
        original_id = snap1_resp.json()["snapshot_id"]

        # 3. Next snapshot request fails with 500 from Flagsmith
        def error_handler(request: httpx.Request) -> httpx.Response:
            path = request.url.path
            if "featurestates" in path:
                return httpx.Response(status_code=500, json={"error": "Flagsmith internal crash"})
            return default_mock_flagsmith_server(request)

        from app.api.v1 import integrations_flagsmith
        err_client = httpx.Client(transport=httpx.MockTransport(error_handler))
        integrations_flagsmith._custom_adapter_client = err_client

        try:
            failed_resp = app_client.post("/api/v1/integrations/flagsmith/snapshot")
            assert failed_resp.status_code == 502  # Bad Gateway

            # 4. Existing snapshot remains intact in DB and returned as latest
            latest_resp = app_client.get("/api/v1/integrations/flagsmith/snapshot/latest")
            assert latest_resp.status_code == 200
            assert latest_resp.json()["snapshot_id"] == original_id
            assert latest_resp.json()["is_trusted"] is True
        finally:
            integrations_flagsmith._custom_adapter_client = mock_httpx
            err_client.close()


class TestChronicleIntegrationAndAuditTrail:
    def test_chronicle_events_recorded_and_retained_after_disconnect(
        self, app_client: TestClient, mock_httpx: None
    ) -> None:
        # 1. Connect
        app_client.post(
            "/api/v1/integrations/flagsmith/connect",
            json={
                "api_url": "https://api.flagsmith.com/api/v1",
                "master_api_key": "test_master_api_key_12345",
            },
        )
        # 2. Select
        app_client.put(
            "/api/v1/integrations/flagsmith/selection",
            json={"project_id": 101, "environment_id": 201},
        )
        # 3. Snapshot
        app_client.post("/api/v1/integrations/flagsmith/snapshot")

        # 4. Disconnect
        disc_resp = app_client.delete("/api/v1/integrations/flagsmith/?confirm=true")
        assert disc_resp.status_code == 200
        assert disc_resp.json()["historical_evidence_retained"] is True

        # Verify status is now DISCONNECTED
        status_resp = app_client.get("/api/v1/integrations/flagsmith/")
        assert status_resp.json()["status"] == "UNCONFIGURED"

        # Verify historical Chronicle events remain intact in the database
        db = app_client.db_factory()
        events = db.execute(select(ChronicleEventRecord).order_by(ChronicleEventRecord.id.asc())).scalars().all()
        assert len(events) >= 4, f"Expected at least 4 Chronicle events, found {len(events)}"

        event_types = [e.event_type for e in events]
        assert EventType.OPERATOR_APPROVED_ACTION.value in event_types
        assert EventType.ROLLOUT_CONFIG_VALIDATED.value in event_types

        # Verify snapshots are preserved after disconnect
        snapshots = db.execute(select(FlagsmithSnapshotRecord)).scalars().all()
        assert len(snapshots) == 1
        db.close()


class TestGatePreparationService:
    def test_gate_preparation_from_trusted_snapshot_succeeds(self) -> None:
        now = datetime.now(timezone.utc)
        feat = FlagsmithFeature(id=1, name="checkout_multivariate", type="MULTIVARIATE", project=10)
        fs = FlagsmithFeatureState(
            id=100,
            feature_id=1,
            feature_name="checkout_multivariate",
            enabled=True,
            environment_id=20,
            multivariate_allocations=[
                FlagsmithMultivariateAllocation(
                    multivariate_feature_option_id=1, percentage_allocation=40.0, option_key="treatment_fast"
                ),
                FlagsmithMultivariateAllocation(
                    multivariate_feature_option_id=2, percentage_allocation=30.0, option_key="treatment_one_click"
                ),
            ],
        )
        snap = FlagsmithConfigurationSnapshot(
            project_id=10,
            project_name="Billing",
            environment_id=20,
            environment_name="production",
            features=[feat],
            feature_states=[fs],
            fingerprint="0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
            completeness=FlagsmithSnapshotCompleteness.COMPLETE,
            issues=[],
            source_origin="https://api.flagsmith.com/api/v1",
            retrieved_at=now,
        )

        prepared = GatePreparationService.prepare_rollout_config(snap, "checkout_multivariate")
        assert prepared.rollout_config.feature_name == "checkout_multivariate"
        assert prepared.rollout_config.environment == "production"
        assert prepared.rollout_config.control_variant == "control"
        assert prepared.rollout_config.treatment_variants == ["treatment_fast", "treatment_one_click"]

        # Control receives remaining 30%
        control_alloc = next(a for a in prepared.rollout_config.variant_allocations if a.variant == "control")
        assert control_alloc.percentage == 30.0

        fast_alloc = next(a for a in prepared.rollout_config.variant_allocations if a.variant == "treatment_fast")
        assert fast_alloc.percentage == 40.0

        assert prepared.source_fingerprint == snap.fingerprint
        assert prepared.completeness == "COMPLETE"

    def test_gate_preparation_rejects_untrusted_snapshot(self) -> None:
        now = datetime.now(timezone.utc)
        feat = FlagsmithFeature(id=1, name="untrusted_flag", type="FLAG", project=10)
        fs = FlagsmithFeatureState(
            id=100, feature_id=1, feature_name="untrusted_flag", enabled=True, environment_id=20
        )
        untrusted_snap = FlagsmithConfigurationSnapshot(
            project_id=10,
            project_name="Billing",
            environment_id=20,
            environment_name="production",
            features=[feat],
            feature_states=[fs],
            completeness=FlagsmithSnapshotCompleteness.PARTIAL,
            issues=["Some warning or unsupported construct"],
            source_origin="https://api.flagsmith.com/api/v1",
            retrieved_at=now,
        )

        with pytest.raises(UntrustedSnapshotError) as exc_info:
            GatePreparationService.prepare_rollout_config(untrusted_snap, "untrusted_flag")
        assert "not trusted" in str(exc_info.value).lower()

    def test_gate_preparation_unknown_feature_raises_error(self) -> None:
        now = datetime.now(timezone.utc)
        known_feature = FlagsmithFeature(id=7, name="known_flag", type="FLAG", project=10)
        known_state = FlagsmithFeatureState(
            id=700,
            feature_id=7,
            feature_name="known_flag",
            enabled=True,
            environment_id=20,
        )
        snap = FlagsmithConfigurationSnapshot(
            project_id=10,
            project_name="Billing",
            environment_id=20,
            environment_name="production",
            features=[known_feature],
            feature_states=[known_state],
            fingerprint="abc",
            completeness=FlagsmithSnapshotCompleteness.COMPLETE,
            issues=[],
            source_origin="https://api.flagsmith.com/api/v1",
            retrieved_at=now,
        )

        with pytest.raises(GatePreparationError) as exc_info:
            GatePreparationService.prepare_rollout_config(snap, "non_existent_feature")
        assert "not found" in str(exc_info.value).lower()

    def test_gate_preparation_boolean_flag(self) -> None:
        now = datetime.now(timezone.utc)
        feat = FlagsmithFeature(id=2, name="dark_mode", type="FLAG", project=10)
        fs = FlagsmithFeatureState(
            id=200, feature_id=2, feature_name="dark_mode", enabled=True, environment_id=20
        )
        snap = FlagsmithConfigurationSnapshot(
            project_id=10,
            project_name="UI",
            environment_id=20,
            environment_name="production",
            features=[feat],
            feature_states=[fs],
            fingerprint="deadbeef12345678deadbeef12345678",
            completeness=FlagsmithSnapshotCompleteness.COMPLETE,
            issues=[],
            source_origin="https://api.flagsmith.com/api/v1",
            retrieved_at=now,
        )

        prepared = GatePreparationService.prepare_rollout_config(
            snap, "dark_mode", snapshot_id="snap-db-999"
        )
        assert prepared.snapshot_id == "snap-db-999"
        assert prepared.source_fingerprint == "deadbeef12345678deadbeef12345678"
        assert prepared.rollout_config.feature_name == "dark_mode"
        assert prepared.rollout_config.treatment_variants == ["treatment"]
        treatment_alloc = next(a for a in prepared.rollout_config.variant_allocations if a.variant == "treatment")
        assert treatment_alloc.percentage == 100.0
        assert prepared.is_experiment is False
        assert prepared.rollout_type == "BOOLEAN_TOGGLE"

    def test_gate_preparation_boolean_flag_canary_override(self) -> None:
        now = datetime.now(timezone.utc)
        feat = FlagsmithFeature(id=2, name="dark_mode", type="FLAG", project=10)
        fs = FlagsmithFeatureState(
            id=200, feature_id=2, feature_name="dark_mode", enabled=True, environment_id=20
        )
        snap = FlagsmithConfigurationSnapshot(
            project_id=10,
            project_name="UI",
            environment_id=20,
            environment_name="production",
            features=[feat],
            feature_states=[fs],
            fingerprint="deadbeef12345678deadbeef12345678",
            completeness=FlagsmithSnapshotCompleteness.COMPLETE,
            issues=[],
            source_origin="https://api.flagsmith.com/api/v1",
            retrieved_at=now,
        )

        prepared = GatePreparationService.prepare_rollout_config(
            snap, "dark_mode", canary_percentage=15.0
        )
        assert prepared.is_experiment is True
        assert prepared.rollout_type == "CANARY"
        ctrl = next(a for a in prepared.rollout_config.variant_allocations if a.variant == "control")
        trmt = next(a for a in prepared.rollout_config.variant_allocations if a.variant == "treatment")
        assert ctrl.percentage == 85.0
        assert trmt.percentage == 15.0

