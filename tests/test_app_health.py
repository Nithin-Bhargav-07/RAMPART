"""Tests for application startup, OpenAPI schema, and health/readiness probes."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import create_app


@pytest.fixture
def client_with_db():
    """Create a TestClient with an isolated in-memory SQLite database."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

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
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


class TestHealthAndReadiness:
    def test_openapi_schema_generated_successfully(self, client_with_db: TestClient) -> None:
        response = client_with_db.get("/api/v1/openapi.json")
        assert response.status_code == 200
        schema = response.json()
        assert schema["info"]["title"] == "RAMPART"
        assert schema["info"]["version"] == "0.1.0"
        assert "/api/v1/health" in schema["paths"]
        assert "/api/v1/ready" in schema["paths"]
        assert "/api/v1/auth/setup" in schema["paths"]
        assert "/api/v1/auth/login" in schema["paths"]

    def test_health_probe_returns_ok(self, client_with_db: TestClient) -> None:
        response = client_with_db.get("/api/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["version"] == "0.1.0"
        assert "environment" in data
        # Ensure zero credentials or connection strings in output
        raw_text = response.text.lower()
        assert "password" not in raw_text
        assert "secret" not in raw_text
        assert "postgres" not in raw_text

    def test_readiness_probe_returns_ready_when_db_connected(
        self, client_with_db: TestClient
    ) -> None:
        response = client_with_db.get("/api/v1/ready")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ready"
        assert data["database"] == "connected"

    def test_readiness_probe_returns_503_when_db_disconnected(self) -> None:
        app = create_app()

        def broken_get_db():
            # Mock broken database connectivity
            class BrokenSession:
                def get_bind(self):
                    # Mock an engine that fails connection
                    broken_engine = create_engine("sqlite:///non_existent_dir/broken.db")
                    return broken_engine

                def close(self):
                    pass

            yield BrokenSession()

        app.dependency_overrides[get_db] = broken_get_db
        with TestClient(app) as client:
            response = client.get("/api/v1/ready")
            assert response.status_code == 503
            data = response.json()
            assert data["status"] == "not_ready"
            assert data["database"] == "disconnected"
            # Ensure no stack traces or connection strings leak
            raw = response.text.lower()
            assert "traceback" not in raw
            assert "password" not in raw

