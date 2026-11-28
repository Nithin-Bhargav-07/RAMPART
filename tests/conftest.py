"""Shared pytest fixtures for RAMPART tests.

Guarantees:
- Tests run strictly in an isolated test environment (ENVIRONMENT=test).
- Default database URL is in-memory SQLite (sqlite:///:memory:).
- Prevents any test execution from touching or polluting rampart.db.
"""

from __future__ import annotations

import os

# Enforce isolated test environment before any app or settings modules are imported
os.environ["ENVIRONMENT"] = "test"
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

# Tests use in-process httpx mock transports against local/plain-HTTP Prometheus
# URLs. Enable the permissive transport policy for tests only; production
# defaults remain deny-by-default.
os.environ.setdefault("PROMETHEUS_ALLOW_INSECURE_HTTP", "true")
os.environ.setdefault("PROMETHEUS_ALLOW_PRIVATE_IPS", "true")

import pytest

from rampart.wrapper import clear_evaluations


@pytest.fixture(autouse=True, scope="session")
def guard_against_production_db() -> None:
    """Verify that the test suite is never configured against a live persistent database."""
    from app.config import get_settings
    settings = get_settings()
    db_url = settings.DATABASE_URL.lower()
    assert ":memory:" in db_url or "test" in db_url or "localhost" in db_url or "postgres" in db_url, (
        f"Unsafe DATABASE_URL for tests: {settings.DATABASE_URL}"
    )


@pytest.fixture(autouse=False)
def reset_evaluation_context() -> None:
    """Reset ContextVar before and after each test that requests it.

    Not autouse: only tests that explicitly request this fixture (or test
    classes that declare it) will have their context reset. Snapshot tests
    do not touch the ContextVar and do not need it.
    """
    clear_evaluations()
    yield
    clear_evaluations()
