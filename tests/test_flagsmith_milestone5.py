"""Targeted tests for Milestone 5: Flagsmith Integration Workflow & Data Integrity.

Covers:
1. Connection validation (successful connection, invalid credentials, timeouts).
2. Existing valid configuration preservation on failed reconnect.
3. Fine-grained status tracking (AUTH_FAILED, CONNECTION_FAILED, CONNECTED, UNCONFIGURED).
4. Project and environment discovery and mismatch validation.
5. Snapshot retrieval, fingerprinting, and preservation of trusted snapshot after failure.
6. Snapshot freshness and staleness calculation (>24h).
7. Concurrency lock on snapshot retrieval (409 Conflict).
8. RBAC enforcement across all roles (ADMIN, OPERATOR, DEVELOPER, unauthenticated).
9. Strict credential redaction in all API responses.
"""

from __future__ import annotations

import threading
from datetime import datetime, timedelta, timezone

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.integrations.flagsmith.chronicle as chronicle_mod
from app.api.v1 import integrations_flagsmith
from app.auth.models import AdminUser
from app.auth.security import create_session, hash_password
from app.config import get_settings
from app.database import Base, get_db
from app.integrations.flagsmith.crypto import decrypt_credential
from app.integrations.flagsmith.db_models import FlagsmithIntegration, FlagsmithSnapshotRecord
from app.main import create_app


# ── Mock Data ────────────────────────────────────────────────────────────────

MOCK_PROJECT_1 = {"id": 101, "name": "ECommerce Core", "organisation": 1, "hide_disabled_flags": False}
MOCK_PROJECT_2 = {"id": 102, "name": "Payments Service", "organisation": 1, "hide_disabled_flags": False}

MOCK_ENV_1 = {"id": 201, "name": "production", "project": 101, "api_key": "ser.mock_env_key_prod_12345"}
MOCK_ENV_2 = {"id": 202, "name": "staging", "project": 101, "api_key": "ser.mock_env_key_stage_12345"}
MOCK_ENV_P2 = {"id": 203, "name": "prod-payments", "project": 102, "api_key": "ser.mock_env_key_p2_12345"}

MOCK_FEATURES = [
    {
        "id": 301,
        "name": "cart_checkout_v3",
        "type": "MULTIVARIATE",
        "default_enabled": True,
        "initial_value": "control",
        "project": 101,
    }
]

MOCK_MV_OPTIONS = [
    {
        "id": 401,
        "feature": 301,
        "type": "unicode",
        "string_value": "variant_treatment",
        "key": "variant_a",
        "default_percentage_allocation": 50.0,
    }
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
                "percentage_allocation": 50.0,
            }
        ],
    }
]


def flagsmith_mock_transport_handler(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if path == "/api/v1/projects/":
        return httpx.Response(status_code=200, json=[MOCK_PROJECT_1, MOCK_PROJECT_2])
    elif path == f"/api/v1/projects/{MOCK_PROJECT_1['id']}/":
        return httpx.Response(status_code=200, json=MOCK_PROJECT_1)
    elif path == f"/api/v1/projects/{MOCK_PROJECT_2['id']}/":
        return httpx.Response(status_code=200, json=MOCK_PROJECT_2)
    elif path == f"/api/v1/projects/{MOCK_PROJECT_1['id']}/environments/":
        return httpx.Response(status_code=200, json=[MOCK_ENV_1, MOCK_ENV_2])
    elif path == f"/api/v1/projects/{MOCK_PROJECT_2['id']}/environments/":
        return httpx.Response(status_code=200, json=[MOCK_ENV_P2])
    elif path == f"/api/v1/environments/{MOCK_ENV_1['api_key']}/":
        return httpx.Response(status_code=200, json=MOCK_ENV_1)
    elif path == f"/api/v1/projects/{MOCK_PROJECT_1['id']}/features/":
        return httpx.Response(status_code=200, json=MOCK_FEATURES)
    elif path == f"/api/v1/projects/{MOCK_PROJECT_1['id']}/features/301/mv-options/":
        return httpx.Response(status_code=200, json=MOCK_MV_OPTIONS)
    elif path == f"/api/v1/projects/{MOCK_PROJECT_1['id']}/segments/":
        return httpx.Response(status_code=200, json=[])
    elif path == "/api/v1/features/feature-segments/":
        return httpx.Response(status_code=200, json=[])
    elif path == f"/api/v1/environments/{MOCK_ENV_1['api_key']}/featurestates/":
        return httpx.Response(
            status_code=200,
            json={
                "count": 1,
                "next": None,
                "results": MOCK_FEATURE_STATES,
            },
        )
    return httpx.Response(status_code=404, json={"detail": f"Not found: {path}"})


# ── Fixtures ─────────────────────────────────────────────────────────────────

@pytest.fixture
def test_setup():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    orig_chronicle_session = chronicle_mod.SessionLocal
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

    # Create users: Admin, Operator, Developer
    db = TestingSessionLocal()
    admin = AdminUser(
        username="admin_user",
        password_hash=hash_password("AdminPass123!"),
        role="ADMIN",
    )
    operator = AdminUser(
        username="operator_user",
        password_hash=hash_password("OperatorPass123!"),
        role="OPERATOR",
    )
    developer = AdminUser(
        username="developer_user",
        password_hash=hash_password("DeveloperPass123!"),
        role="DEVELOPER",
    )
    db.add_all([admin, operator, developer])
    db.commit()
    db.refresh(admin)
    db.refresh(operator)
    db.refresh(developer)

    admin_session, admin_raw = create_session(db, admin)
    operator_session, operator_raw = create_session(db, operator)
    developer_session, developer_raw = create_session(db, developer)
    db.close()

    settings = get_settings()

    # Create clients
    admin_client = TestClient(app)
    admin_client.cookies.set(settings.SESSION_COOKIE_NAME, admin_raw)
    admin_client.headers["X-CSRF-Token"] = admin_session.csrf_token

    operator_client = TestClient(app)
    operator_client.cookies.set(settings.SESSION_COOKIE_NAME, operator_raw)
    operator_client.headers["X-CSRF-Token"] = operator_session.csrf_token

    developer_client = TestClient(app)
    developer_client.cookies.set(settings.SESSION_COOKIE_NAME, developer_raw)
    developer_client.headers["X-CSRF-Token"] = developer_session.csrf_token

    unauth_client = TestClient(app)

    # Set mock transport
    mock_client = httpx.Client(transport=httpx.MockTransport(flagsmith_mock_transport_handler))
    integrations_flagsmith._custom_adapter_client = mock_client

    yield {
        "admin_client": admin_client,
        "operator_client": operator_client,
        "developer_client": developer_client,
        "unauth_client": unauth_client,
        "db_factory": TestingSessionLocal,
    }

    integrations_flagsmith._custom_adapter_client = None
    mock_client.close()
    app.dependency_overrides.clear()
    chronicle_mod.SessionLocal = orig_chronicle_session


# ── Tests ────────────────────────────────────────────────────────────────────

class TestFlagsmithConnectionAndCredentials:
    def test_connect_success_stores_encrypted_key_and_masks_response(self, test_setup):
        client: TestClient = test_setup["admin_client"]
        resp = client.post(
            "/api/v1/integrations/flagsmith/connect",
            json={
                "api_url": "https://api.flagsmith.com/api/v1",
                "master_api_key": "master_api_key_initial_12345",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["is_configured"] is True
        assert data["status"] == "CONNECTED"
        assert data["master_api_key_last_four"] == "2345"
        # Secret key must never appear in response
        assert "master_api_key_initial_12345" not in resp.text

        # Verify DB ciphertext
        db = test_setup["db_factory"]()
        rec = db.execute(select(FlagsmithIntegration)).scalar_one()
        assert rec.encrypted_master_api_key != "master_api_key_initial_12345"
        assert decrypt_credential(rec.encrypted_master_api_key) == "master_api_key_initial_12345"
        db.close()

    def test_invalid_credentials_do_not_erase_existing_valid_configuration(self, test_setup):
        """Requirement: Invalid credentials must not erase an existing valid configuration."""
        client: TestClient = test_setup["admin_client"]

        # 1. Establish initial valid configuration
        client.post(
            "/api/v1/integrations/flagsmith/connect",
            json={
                "api_url": "https://api.flagsmith.com/api/v1",
                "master_api_key": "valid_master_api_key_12345",
            },
        )

        # 2. Attempt connect with invalid credentials that fail auth
        def auth_failure_handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(status_code=401, json={"detail": "Invalid Master API Key"})

        bad_client = httpx.Client(transport=httpx.MockTransport(auth_failure_handler))
        integrations_flagsmith._custom_adapter_client = bad_client

        try:
            failed_resp = client.post(
                "/api/v1/integrations/flagsmith/connect",
                json={
                    "api_url": "https://api.flagsmith.com/api/v1",
                    "master_api_key": "bad_invalid_key_99999",
                },
            )
            assert failed_resp.status_code == 400

            # 3. Verify that the previous valid credentials are still in the database intact!
            db = test_setup["db_factory"]()
            rec = db.execute(select(FlagsmithIntegration)).scalar_one()
            assert decrypt_credential(rec.encrypted_master_api_key) == "valid_master_api_key_12345"
            assert rec.master_api_key_last_four == "2345"
            assert rec.status == "CONNECTED"
            db.close()
        finally:
            bad_client.close()
            integrations_flagsmith._custom_adapter_client = httpx.Client(
                transport=httpx.MockTransport(flagsmith_mock_transport_handler)
            )

    def test_test_connection_distinguishes_auth_failure_and_connection_failure(self, test_setup):
        """Requirement: Interface must clearly distinguish Authentication failed vs Connection failed."""
        client: TestClient = test_setup["admin_client"]

        # Initial connect
        client.post(
            "/api/v1/integrations/flagsmith/connect",
            json={
                "api_url": "https://api.flagsmith.com/api/v1",
                "master_api_key": "valid_master_api_key_12345",
            },
        )

        # Simulate 401 Auth Failure on /test
        def auth_fail(req: httpx.Request):
            return httpx.Response(status_code=401, json={"detail": "Unauthorized"})

        c_auth = httpx.Client(transport=httpx.MockTransport(auth_fail))
        integrations_flagsmith._custom_adapter_client = c_auth
        try:
            resp1 = client.post("/api/v1/integrations/flagsmith/test")
            assert resp1.status_code == 200
            data1 = resp1.json()
            assert data1["success"] is False
            assert data1["error_type"] == "AUTHENTICATION_FAILED"

            # Check status endpoint
            status_resp1 = client.get("/api/v1/integrations/flagsmith/")
            assert status_resp1.json()["status"] == "AUTH_FAILED"
            assert status_resp1.json()["last_connection_test_success"] is False
        finally:
            c_auth.close()

        # Simulate Network Timeout on /test
        def timeout_fail(req: httpx.Request):
            raise httpx.ConnectTimeout("Network unreachable")

        c_timeout = httpx.Client(transport=httpx.MockTransport(timeout_fail))
        integrations_flagsmith._custom_adapter_client = c_timeout
        try:
            resp2 = client.post("/api/v1/integrations/flagsmith/test")
            assert resp2.status_code == 200
            data2 = resp2.json()
            assert data2["success"] is False
            assert data2["error_type"] == "TIMEOUT"

            # Check status endpoint
            status_resp2 = client.get("/api/v1/integrations/flagsmith/")
            assert status_resp2.json()["status"] == "CONNECTION_FAILED"
            assert status_resp2.json()["last_connection_test_success"] is False
        finally:
            c_timeout.close()
            integrations_flagsmith._custom_adapter_client = httpx.Client(
                transport=httpx.MockTransport(flagsmith_mock_transport_handler)
            )


class TestProjectAndEnvironmentSelection:
    def test_project_and_environment_discovery_and_selection(self, test_setup):
        client: TestClient = test_setup["admin_client"]

        # Connect
        client.post(
            "/api/v1/integrations/flagsmith/connect",
            json={
                "api_url": "https://api.flagsmith.com/api/v1",
                "master_api_key": "valid_master_api_key_12345",
            },
        )

        # List projects
        p_resp = client.get("/api/v1/integrations/flagsmith/projects")
        assert p_resp.status_code == 200
        projects = p_resp.json()
        assert len(projects) == 2
        assert projects[0]["name"] == "ECommerce Core"

        # List environments for project 101
        e_resp = client.get("/api/v1/integrations/flagsmith/projects/101/environments")
        assert e_resp.status_code == 200
        envs = e_resp.json()
        assert len(envs) == 2
        assert envs[0]["name"] == "production"
        assert envs[0]["api_key_masked"] is not None
        assert "mock_env_key_prod_12345" not in envs[0]["api_key_masked"]

        # Select project 101 and environment 201
        sel_resp = client.put(
            "/api/v1/integrations/flagsmith/selection",
            json={"project_id": 101, "environment_id": 201},
        )
        assert sel_resp.status_code == 200
        data = sel_resp.json()
        assert data["selected_project_id"] == 101
        assert data["selected_environment_id"] == 201
        assert data["selected_project_name"] == "ECommerce Core"
        assert data["selected_environment_name"] == "production"

    def test_selection_rejects_environment_belonging_to_another_project(self, test_setup):
        """Requirement: Changing projects must invalidate the previously selected environment."""
        client: TestClient = test_setup["admin_client"]

        client.post(
            "/api/v1/integrations/flagsmith/connect",
            json={
                "api_url": "https://api.flagsmith.com/api/v1",
                "master_api_key": "valid_master_api_key_12345",
            },
        )

        # Attempt to select Project 102 with Environment 201 (which belongs to 101)
        bad_sel = client.put(
            "/api/v1/integrations/flagsmith/selection",
            json={"project_id": 102, "environment_id": 201},
        )
        assert bad_sel.status_code == 400
        assert "does not belong to Project 102" in bad_sel.json()["detail"]

    def test_credential_change_invalidates_previous_selection(self, test_setup):
        """Changing credentials must clear prior project and environment selection."""
        client: TestClient = test_setup["admin_client"]

        # Initial connect and select
        client.post(
            "/api/v1/integrations/flagsmith/connect",
            json={
                "api_url": "https://api.flagsmith.com/api/v1",
                "master_api_key": "initial_key_12345",
            },
        )
        client.put(
            "/api/v1/integrations/flagsmith/selection",
            json={"project_id": 101, "environment_id": 201},
        )

        status_before = client.get("/api/v1/integrations/flagsmith/").json()
        assert status_before["selected_project_id"] == 101

        # Reconnect with a DIFFERENT Master API Key
        reconnect_resp = client.post(
            "/api/v1/integrations/flagsmith/connect",
            json={
                "api_url": "https://api.flagsmith.com/api/v1",
                "master_api_key": "different_new_org_key_99999",
            },
        )
        assert reconnect_resp.status_code == 200
        data_after = reconnect_resp.json()
        # Previous project selection must be cleared
        assert data_after["selected_project_id"] is None
        assert data_after["selected_environment_id"] is None


class TestSnapshotRetrievalAndFreshness:
    def test_snapshot_retrieval_and_freshness_reporting(self, test_setup):
        client: TestClient = test_setup["admin_client"]

        # Connect & Select
        client.post(
            "/api/v1/integrations/flagsmith/connect",
            json={
                "api_url": "https://api.flagsmith.com/api/v1",
                "master_api_key": "valid_master_api_key_12345",
            },
        )
        client.put(
            "/api/v1/integrations/flagsmith/selection",
            json={"project_id": 101, "environment_id": 201},
        )

        # Retrieve fresh snapshot
        snap_resp = client.post("/api/v1/integrations/flagsmith/snapshot")
        assert snap_resp.status_code == 200
        snap = snap_resp.json()
        assert snap["is_trusted"] is True
        assert snap["features_count"] == 1
        assert snap["completeness"] == "COMPLETE"
        assert len(snap["fingerprint"]) == 64

        # Verify status endpoint freshness
        st_resp = client.get("/api/v1/integrations/flagsmith/")
        st_data = st_resp.json()
        assert st_data["has_trusted_snapshot"] is True
        assert st_data["snapshot_freshness_seconds"] is not None
        assert st_data["snapshot_freshness_seconds"] < 60  # freshly fetched
        assert st_data["is_snapshot_stale"] is False

    def test_stale_snapshot_identified_after_24_hours(self, test_setup):
        """Requirement: A stale snapshot must not be presented as current."""
        client: TestClient = test_setup["admin_client"]

        # Connect & Select
        client.post(
            "/api/v1/integrations/flagsmith/connect",
            json={
                "api_url": "https://api.flagsmith.com/api/v1",
                "master_api_key": "valid_master_api_key_12345",
            },
        )
        client.put(
            "/api/v1/integrations/flagsmith/selection",
            json={"project_id": 101, "environment_id": 201},
        )
        client.post("/api/v1/integrations/flagsmith/snapshot")

        # Manually backdate the retrieved_at timestamp in the database to 25 hours ago
        db = test_setup["db_factory"]()
        old_time = datetime.now(timezone.utc) - timedelta(hours=25)
        rec = db.execute(select(FlagsmithSnapshotRecord)).scalar_one()
        rec.retrieved_at = old_time
        db.commit()
        db.close()

        # Check status endpoint: should be flagged as stale
        st_resp = client.get("/api/v1/integrations/flagsmith/")
        st_data = st_resp.json()
        assert st_data["is_snapshot_stale"] is True
        assert st_data["snapshot_freshness_seconds"] > 86400

    def test_concurrent_snapshot_retrieval_rejected_with_409(self, test_setup):
        """Requirement: Prevent concurrent or duplicate snapshot operations from corrupting state."""
        client: TestClient = test_setup["admin_client"]

        # Connect & Select
        client.post(
            "/api/v1/integrations/flagsmith/connect",
            json={
                "api_url": "https://api.flagsmith.com/api/v1",
                "master_api_key": "valid_master_api_key_12345",
            },
        )
        client.put(
            "/api/v1/integrations/flagsmith/selection",
            json={"project_id": 101, "environment_id": 201},
        )

        # Acquire lock to simulate concurrent operation in progress
        assert integrations_flagsmith._snapshot_lock.acquire(blocking=False)
        try:
            conflict_resp = client.post("/api/v1/integrations/flagsmith/snapshot")
            assert conflict_resp.status_code == 409
            assert "already in progress" in conflict_resp.json()["detail"]
        finally:
            integrations_flagsmith._snapshot_lock.release()


class TestRBACEnforcement:
    """Requirement: only ADMIN users can create or modify integration configuration.
    Other roles may view integration health and available snapshot information."""

    def test_developer_and_operator_can_view_health_and_snapshot(self, test_setup):
        admin_client: TestClient = test_setup["admin_client"]
        dev_client: TestClient = test_setup["developer_client"]
        op_client: TestClient = test_setup["operator_client"]

        # Setup integration by admin
        admin_client.post(
            "/api/v1/integrations/flagsmith/connect",
            json={
                "api_url": "https://api.flagsmith.com/api/v1",
                "master_api_key": "valid_master_api_key_12345",
            },
        )
        admin_client.put(
            "/api/v1/integrations/flagsmith/selection",
            json={"project_id": 101, "environment_id": 201},
        )
        admin_client.post("/api/v1/integrations/flagsmith/snapshot")

        # Developer can view status
        dev_status = dev_client.get("/api/v1/integrations/flagsmith/")
        assert dev_status.status_code == 200
        assert dev_status.json()["is_configured"] is True
        assert dev_status.json()["status"] == "CONNECTED"

        # Developer can view latest snapshot
        dev_snap = dev_client.get("/api/v1/integrations/flagsmith/snapshot/latest")
        assert dev_snap.status_code == 200
        assert dev_snap.json()["is_trusted"] is True

        # Operator can view status and latest snapshot
        op_status = op_client.get("/api/v1/integrations/flagsmith/")
        assert op_status.status_code == 200

        op_snap = op_client.get("/api/v1/integrations/flagsmith/snapshot/latest")
        assert op_snap.status_code == 200

    def test_developer_and_operator_cannot_modify_configuration(self, test_setup):
        dev_client: TestClient = test_setup["developer_client"]
        op_client: TestClient = test_setup["operator_client"]

        # Developer mutations blocked with 403
        assert dev_client.post("/api/v1/integrations/flagsmith/connect", json={"api_url": "x", "master_api_key": "y"}).status_code == 403
        assert dev_client.post("/api/v1/integrations/flagsmith/test").status_code == 403
        assert dev_client.get("/api/v1/integrations/flagsmith/projects").status_code == 403
        assert dev_client.get("/api/v1/integrations/flagsmith/projects/101/environments").status_code == 403
        assert dev_client.put("/api/v1/integrations/flagsmith/selection", json={"project_id": 101, "environment_id": 201}).status_code == 403
        assert dev_client.post("/api/v1/integrations/flagsmith/snapshot").status_code == 403
        assert dev_client.delete("/api/v1/integrations/flagsmith/").status_code == 403

        # Operator mutations blocked with 403
        assert op_client.post("/api/v1/integrations/flagsmith/connect", json={"api_url": "x", "master_api_key": "y"}).status_code == 403
        assert op_client.post("/api/v1/integrations/flagsmith/test").status_code == 403
        assert op_client.get("/api/v1/integrations/flagsmith/projects").status_code == 403
        assert op_client.get("/api/v1/integrations/flagsmith/projects/101/environments").status_code == 403
        assert op_client.put("/api/v1/integrations/flagsmith/selection", json={"project_id": 101, "environment_id": 201}).status_code == 403
        assert op_client.post("/api/v1/integrations/flagsmith/snapshot").status_code == 403
        assert op_client.delete("/api/v1/integrations/flagsmith/").status_code == 403

    def test_unauthenticated_requests_rejected_with_401(self, test_setup):
        unauth_client: TestClient = test_setup["unauth_client"]

        assert unauth_client.get("/api/v1/integrations/flagsmith/").status_code == 401
        assert unauth_client.get("/api/v1/integrations/flagsmith/snapshot/latest").status_code == 401
        assert unauth_client.post("/api/v1/integrations/flagsmith/connect").status_code == 401
        assert unauth_client.post("/api/v1/integrations/flagsmith/test").status_code == 401
        assert unauth_client.get("/api/v1/integrations/flagsmith/projects").status_code == 401
        assert unauth_client.put("/api/v1/integrations/flagsmith/selection").status_code == 401
        assert unauth_client.post("/api/v1/integrations/flagsmith/snapshot").status_code == 401
        assert unauth_client.delete("/api/v1/integrations/flagsmith/").status_code == 401
