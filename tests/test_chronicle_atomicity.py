"""Failure-injection tests for Chronicle transaction atomicity.

Each state-changing Flagsmith/Prometheus integration operation must commit its
business-state change and its Chronicle audit event in the same transaction.
When the Chronicle append fails, the API must return 503 and the business-state
change must be absent (or unchanged) after the request.
"""

from __future__ import annotations

from datetime import datetime, timezone

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.integrations.flagsmith.chronicle as fs_chronicle
import app.integrations.prometheus.chronicle as prom_chronicle
from app.api.v1 import integrations_flagsmith, integrations_prometheus
from app.auth.models import AdminUser
from app.auth.security import create_session, hash_password
from app.config import get_settings
from app.database import Base, get_db
from app.integrations.flagsmith.crypto import decrypt_credential, encrypt_credential
from app.integrations.flagsmith.db_models import (
    FlagsmithIntegration,
    FlagsmithSnapshotRecord,
)
from app.integrations.prometheus.db_models import PrometheusIntegration
from app.main import create_app
from rampart.chronicle.repository import ChronicleRepository
from rampart.chronicle.schema import ChronicleEventRecord
from tests.test_flagsmith_integration_app import default_mock_flagsmith_server

FLAGSMITH_URL = "https://api.flagsmith.com/api/v1"
FLAGSMITH_KEY = "fs_test_master_api_key_12345"


@pytest.fixture
def atomicity_client():
    """Isolated in-memory DB with both Chronicle modules bound to it."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(
        bind=engine, autoflush=False, expire_on_commit=False
    )

    original_fs_sessionmaker = fs_chronicle.SessionLocal
    original_prom_sessionmaker = prom_chronicle.SessionLocal
    fs_chronicle.SessionLocal = TestingSessionLocal
    prom_chronicle.SessionLocal = TestingSessionLocal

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

    db = TestingSessionLocal()
    admin = AdminUser(
        username="atomicity_admin",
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

    yield client

    app.dependency_overrides.clear()
    integrations_flagsmith._custom_adapter_client = None
    integrations_prometheus._custom_prometheus_client = None
    fs_chronicle.SessionLocal = original_fs_sessionmaker
    prom_chronicle.SessionLocal = original_prom_sessionmaker


@pytest.fixture
def flagsmith_mock():
    client = httpx.Client(transport=httpx.MockTransport(default_mock_flagsmith_server))
    integrations_flagsmith._custom_adapter_client = client
    yield client
    client.close()


@pytest.fixture
def prometheus_mock():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/v1/query":
            return httpx.Response(
                200,
                json={
                    "status": "success",
                    "data": {
                        "resultType": "vector",
                        "result": [{"metric": {}, "value": [1700000000.0, "1"]}],
                    },
                },
            )
        if request.url.path == "/api/v1/label/__name__/values":
            return httpx.Response(
                200,
                json={
                    "status": "success",
                    "data": [
                        "rampart_feature_evaluations_total",
                        "rampart_feature_evaluation_duration_seconds_bucket",
                    ],
                },
            )
        return httpx.Response(404)

    client = httpx.Client(
        transport=httpx.MockTransport(handler), base_url="http://prometheus.local"
    )
    integrations_prometheus._custom_prometheus_client = client
    yield client
    client.close()


@pytest.fixture
def fail_chronicle(monkeypatch):
    """Simulate a Chronicle storage failure at the repository boundary."""

    def _raise(*args, **kwargs):
        raise RuntimeError("simulated Chronicle storage failure")

    monkeypatch.setattr(ChronicleRepository, "append_event", _raise)


def _seed_flagsmith(
    db_factory,
    *,
    api_url: str = FLAGSMITH_URL,
    master_key: str = FLAGSMITH_KEY,
    status: str = "CONNECTED",
    selected: bool = False,
    selected_env_key: str | None = None,
) -> None:
    db = db_factory()
    now = datetime.now(timezone.utc)
    integration = FlagsmithIntegration(
        singleton_lock=1,
        api_url=api_url,
        encrypted_master_api_key=encrypt_credential(master_key),
        master_api_key_last_four=master_key[-4:],
        status=status,
        selected_project_id=101 if selected else None,
        selected_project_name="Payments Service" if selected else None,
        selected_environment_id=201 if selected else None,
        selected_environment_name="production" if selected else None,
        selected_environment_api_key=(
            encrypt_credential(selected_env_key) if selected_env_key else None
        ),
        last_connection_test_at=now,
        last_connection_test_success=True,
        last_successful_connection_at=now,
        created_at=now,
        updated_at=now,
    )
    db.add(integration)
    db.commit()
    db.close()


def _seed_prometheus(
    db_factory,
    *,
    api_url: str = "http://prometheus.local",
    status: str = "CONNECTED",
    metric_mappings: dict | None = None,
    with_credentials: bool = False,
) -> None:
    db = db_factory()
    now = datetime.now(timezone.utc)
    integration = PrometheusIntegration(
        singleton_lock=1,
        api_url=api_url,
        auth_type="NONE",
        encrypted_credentials=(
            encrypt_credential('{"username": "u", "password": "p"}')
            if with_credentials
            else None
        ),
        verify_tls=True,
        status=status,
        metric_mappings=metric_mappings or {},
        last_connection_test_at=now,
        last_connection_test_success=True,
        last_successful_connection_at=now,
        created_at=now,
        updated_at=now,
    )
    db.add(integration)
    db.commit()
    db.close()


def _chronicle_count(db_factory) -> int:
    db = db_factory()
    count = len(db.execute(select(ChronicleEventRecord)).scalars().all())
    db.close()
    return count


# ── Flagsmith atomicity ──────────────────────────────────────────────────────


class TestFlagsmithChronicleAtomicity:
    def test_connect_create_commits_state_and_event_together(
        self, atomicity_client: TestClient, flagsmith_mock
    ) -> None:
        resp = atomicity_client.post(
            "/api/v1/integrations/flagsmith/connect",
            json={"api_url": FLAGSMITH_URL, "master_api_key": FLAGSMITH_KEY},
        )
        assert resp.status_code == 200, resp.text

        db = atomicity_client.db_factory()
        assert db.execute(select(FlagsmithIntegration)).scalar_one_or_none() is not None
        events = db.execute(select(ChronicleEventRecord)).scalars().all()
        assert any(
            e.payload.get("operation") == "CONNECT" for e in events
        ), "Successful connect must persist its Chronicle event"
        db.close()

    def test_connect_create_rolls_back_when_chronicle_fails(
        self, atomicity_client: TestClient, flagsmith_mock, fail_chronicle
    ) -> None:
        resp = atomicity_client.post(
            "/api/v1/integrations/flagsmith/connect",
            json={"api_url": FLAGSMITH_URL, "master_api_key": FLAGSMITH_KEY},
        )
        assert resp.status_code == 503
        assert "operation was not confirmed" in resp.json()["detail"]

        db = atomicity_client.db_factory()
        assert db.execute(select(FlagsmithIntegration)).scalar_one_or_none() is None
        assert _chronicle_count(atomicity_client.db_factory) == 0
        db.close()

    def test_connect_update_rolls_back_when_chronicle_fails(
        self, atomicity_client: TestClient, flagsmith_mock, fail_chronicle
    ) -> None:
        old_url = "https://old.flagsmith.local/api/v1"
        old_key = "old_master_api_key_9999"
        _seed_flagsmith(atomicity_client.db_factory, api_url=old_url, master_key=old_key)

        resp = atomicity_client.post(
            "/api/v1/integrations/flagsmith/connect",
            json={"api_url": FLAGSMITH_URL, "master_api_key": FLAGSMITH_KEY},
        )
        assert resp.status_code == 503

        db = atomicity_client.db_factory()
        integration = db.execute(select(FlagsmithIntegration)).scalar_one()
        assert integration.api_url == old_url
        assert decrypt_credential(integration.encrypted_master_api_key) == old_key
        assert _chronicle_count(atomicity_client.db_factory) == 0
        db.close()

    def test_test_connection_rolls_back_health_update_when_chronicle_fails(
        self, atomicity_client: TestClient, flagsmith_mock, fail_chronicle
    ) -> None:
        _seed_flagsmith(atomicity_client.db_factory)
        db = atomicity_client.db_factory()
        before = db.execute(select(FlagsmithIntegration)).scalar_one()
        before_test_at = before.last_connection_test_at
        before_status = before.status
        db.close()

        resp = atomicity_client.post("/api/v1/integrations/flagsmith/test")
        assert resp.status_code == 503

        db = atomicity_client.db_factory()
        integration = db.execute(select(FlagsmithIntegration)).scalar_one()
        assert integration.last_connection_test_at == before_test_at
        assert integration.status == before_status
        assert _chronicle_count(atomicity_client.db_factory) == 0
        db.close()

    def test_selection_rolls_back_when_chronicle_fails(
        self, atomicity_client: TestClient, flagsmith_mock, fail_chronicle
    ) -> None:
        _seed_flagsmith(atomicity_client.db_factory, selected=False)

        resp = atomicity_client.put(
            "/api/v1/integrations/flagsmith/selection",
            json={"project_id": 101, "environment_id": 201},
        )
        assert resp.status_code == 503

        db = atomicity_client.db_factory()
        integration = db.execute(select(FlagsmithIntegration)).scalar_one()
        assert integration.selected_project_id is None
        assert integration.selected_environment_id is None
        assert integration.selected_environment_api_key is None
        assert _chronicle_count(atomicity_client.db_factory) == 0
        db.close()

    def test_snapshot_retrieval_rolls_back_when_chronicle_fails(
        self, atomicity_client: TestClient, flagsmith_mock, fail_chronicle
    ) -> None:
        _seed_flagsmith(
            atomicity_client.db_factory,
            selected=True,
            selected_env_key="prod_env_secret_key_12345",
        )

        resp = atomicity_client.post("/api/v1/integrations/flagsmith/snapshot")
        assert resp.status_code == 503

        db = atomicity_client.db_factory()
        assert db.execute(select(FlagsmithSnapshotRecord)).scalar_one_or_none() is None
        integration = db.execute(select(FlagsmithIntegration)).scalar_one()
        assert integration.last_snapshot_retrieval_at is None
        assert _chronicle_count(atomicity_client.db_factory) == 0
        db.close()

    def test_disconnect_rolls_back_when_chronicle_fails(
        self, atomicity_client: TestClient, fail_chronicle
    ) -> None:
        _seed_flagsmith(atomicity_client.db_factory)

        resp = atomicity_client.delete(
            "/api/v1/integrations/flagsmith/?confirm=true"
        )
        assert resp.status_code == 503

        db = atomicity_client.db_factory()
        integration = db.execute(select(FlagsmithIntegration)).scalar_one()
        assert integration.status == "CONNECTED"
        assert integration.encrypted_master_api_key
        assert _chronicle_count(atomicity_client.db_factory) == 0
        db.close()

    def test_failed_connection_audit_failure_returns_503(
        self, atomicity_client: TestClient, fail_chronicle
    ) -> None:
        """A Chronicle failure must not be masked by the original 400/401 error."""
        failing_client = httpx.Client(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(401, json={"detail": "Invalid key"})
            )
        )
        integrations_flagsmith._custom_adapter_client = failing_client
        try:
            resp = atomicity_client.post(
                "/api/v1/integrations/flagsmith/connect",
                json={"api_url": FLAGSMITH_URL, "master_api_key": FLAGSMITH_KEY},
            )
        finally:
            failing_client.close()

        assert resp.status_code == 503
        assert "operation was not confirmed" in resp.json()["detail"]

        db = atomicity_client.db_factory()
        assert db.execute(select(FlagsmithIntegration)).scalar_one_or_none() is None
        assert _chronicle_count(atomicity_client.db_factory) == 0
        db.close()


# ── Prometheus atomicity ─────────────────────────────────────────────────────


class TestPrometheusChronicleAtomicity:
    def test_connect_create_commits_state_and_event_together(
        self, atomicity_client: TestClient, prometheus_mock
    ) -> None:
        resp = atomicity_client.post(
            "/api/v1/integrations/prometheus/connect",
            json={"api_url": "http://prometheus.local"},
        )
        assert resp.status_code == 200, resp.text

        db = atomicity_client.db_factory()
        assert db.execute(select(PrometheusIntegration)).scalar_one_or_none() is not None
        events = db.execute(select(ChronicleEventRecord)).scalars().all()
        assert any(
            e.payload.get("action") == "CONNECT" for e in events
        ), "Successful connect must persist its Chronicle event"
        db.close()

    def test_connect_create_rolls_back_when_chronicle_fails(
        self, atomicity_client: TestClient, prometheus_mock, fail_chronicle
    ) -> None:
        resp = atomicity_client.post(
            "/api/v1/integrations/prometheus/connect",
            json={"api_url": "http://prometheus.local"},
        )
        assert resp.status_code == 503
        assert "operation was not confirmed" in resp.json()["detail"]

        db = atomicity_client.db_factory()
        assert db.execute(select(PrometheusIntegration)).scalar_one_or_none() is None
        assert _chronicle_count(atomicity_client.db_factory) == 0
        db.close()

    def test_connect_update_rolls_back_when_chronicle_fails(
        self, atomicity_client: TestClient, prometheus_mock, fail_chronicle
    ) -> None:
        old_url = "http://old-prometheus.local"
        _seed_prometheus(atomicity_client.db_factory, api_url=old_url)

        resp = atomicity_client.post(
            "/api/v1/integrations/prometheus/connect",
            json={"api_url": "http://prometheus.local"},
        )
        assert resp.status_code == 503

        db = atomicity_client.db_factory()
        integration = db.execute(select(PrometheusIntegration)).scalar_one()
        assert integration.api_url == old_url
        assert _chronicle_count(atomicity_client.db_factory) == 0
        db.close()

    def test_test_connection_rolls_back_health_update_when_chronicle_fails(
        self, atomicity_client: TestClient, prometheus_mock, fail_chronicle
    ) -> None:
        _seed_prometheus(atomicity_client.db_factory)
        db = atomicity_client.db_factory()
        before = db.execute(select(PrometheusIntegration)).scalar_one()
        before_test_at = before.last_connection_test_at
        before_status = before.status
        db.close()

        resp = atomicity_client.post("/api/v1/integrations/prometheus/test")
        assert resp.status_code == 503

        db = atomicity_client.db_factory()
        integration = db.execute(select(PrometheusIntegration)).scalar_one()
        assert integration.last_connection_test_at == before_test_at
        assert integration.status == before_status
        assert _chronicle_count(atomicity_client.db_factory) == 0
        db.close()

    def test_mappings_roll_back_when_chronicle_fails(
        self, atomicity_client: TestClient, fail_chronicle
    ) -> None:
        _seed_prometheus(atomicity_client.db_factory, metric_mappings={})

        resp = atomicity_client.put(
            "/api/v1/integrations/prometheus/mappings",
            json={"evaluations_metric": "custom_evals_total"},
        )
        assert resp.status_code == 503

        db = atomicity_client.db_factory()
        integration = db.execute(select(PrometheusIntegration)).scalar_one()
        assert integration.metric_mappings == {}
        assert _chronicle_count(atomicity_client.db_factory) == 0
        db.close()

    def test_disconnect_rolls_back_when_chronicle_fails(
        self, atomicity_client: TestClient, fail_chronicle
    ) -> None:
        _seed_prometheus(atomicity_client.db_factory, with_credentials=True)

        resp = atomicity_client.delete("/api/v1/integrations/prometheus/")
        assert resp.status_code == 503

        db = atomicity_client.db_factory()
        integration = db.execute(select(PrometheusIntegration)).scalar_one()
        assert integration.status == "CONNECTED"
        assert integration.encrypted_credentials is not None
        assert _chronicle_count(atomicity_client.db_factory) == 0
        db.close()

    def test_failed_connection_audit_failure_returns_503(
        self, atomicity_client: TestClient, fail_chronicle
    ) -> None:
        """A Chronicle failure must not be masked by the original connection error."""
        failing_client = httpx.Client(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(500, text="upstream unavailable")
            ),
            base_url="http://prometheus.local",
        )
        integrations_prometheus._custom_prometheus_client = failing_client
        try:
            resp = atomicity_client.post(
                "/api/v1/integrations/prometheus/connect",
                json={"api_url": "http://prometheus.local"},
            )
        finally:
            failing_client.close()

        assert resp.status_code == 503
        assert "operation was not confirmed" in resp.json()["detail"]

        db = atomicity_client.db_factory()
        assert db.execute(select(PrometheusIntegration)).scalar_one_or_none() is None
        assert _chronicle_count(atomicity_client.db_factory) == 0
        db.close()
