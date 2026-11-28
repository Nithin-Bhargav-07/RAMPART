"""Comprehensive tests for Milestone 2: Persistent Investigations and Rollout Lifecycle.

Verifies:
1. Investigation creation, stable finding identity, and deduplication across Guard evaluation cycles.
2. Investigation assignment rules (Admin/Operator allowed; Developer/inactive rejected).
3. Investigation status transitions (Open -> Acknowledged -> Investigating -> Resolved/Dismissed).
4. Investigation notes (Developer permitted, append-only, validation).
5. Rollout lifecycle transitions, transition matrix, and immutable terminal states.
6. RBAC enforcement across all endpoints (Admin, Operator, Developer, Unauthenticated).
7. Chronicle audit trail integration with PII compliance (no user_id top-level keys).
8. System decoupling (Guard, Investigation, and Rollout Lifecycle independence).
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.integrations.flagsmith.chronicle as flagsmith_chronicle_mod
import app.integrations.prometheus.chronicle as prometheus_chronicle_mod
from app.api.v1 import integrations_prometheus
from app.auth.models import AdminUser, UserRole
from app.auth.security import create_session, hash_password
from app.config import get_settings
from app.database import Base, get_db
from app.integrations.flagsmith.db_models import FlagsmithSnapshotRecord
from app.integrations.flagsmith.models import (
    FlagsmithConfigurationSnapshot,
    FlagsmithFeature,
    FlagsmithFeatureState,
    FlagsmithMultivariateAllocation,
    FlagsmithSnapshotCompleteness,
)
from app.investigations.db_models import InvestigationNoteRecord, InvestigationRecord
from app.investigations.schemas import InvestigationSeverity, InvestigationStatus
from app.main import create_app
from app.rollouts.db_models import RolloutLifecycleTransitionRecord, RolloutRecord
from app.rollouts.lifecycle import RolloutLifecycleState
from app.services import gate_orchestrator, guard_orchestrator
from src.rampart.chronicle.models import EventType
from src.rampart.chronicle.repository import ChronicleRepository


# ── Fixtures & Setup ──────────────────────────────────────────────────────────

@pytest.fixture
def test_env():
    """Isolated test environment with SQLite, pre-seeded Admin, Operator, Developer users."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    flagsmith_chronicle_mod.SessionLocal = TestingSessionLocal
    prometheus_chronicle_mod.SessionLocal = TestingSessionLocal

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

    # Seed users
    db = TestingSessionLocal()
    admin = AdminUser(
        username="admin_user",
        password_hash=hash_password("AdminPass2026!"),
        role=UserRole.ADMIN.value,
        is_active=True,
        full_name="System Administrator",
    )
    operator = AdminUser(
        username="operator_user",
        password_hash=hash_password("OperatorPass2026!"),
        role=UserRole.OPERATOR.value,
        is_active=True,
        full_name="Operations Engineer",
    )
    developer = AdminUser(
        username="developer_user",
        password_hash=hash_password("DeveloperPass2026!"),
        role=UserRole.DEVELOPER.value,
        is_active=True,
        full_name="Software Developer",
    )
    inactive_operator = AdminUser(
        username="inactive_operator",
        password_hash=hash_password("InactivePass2026!"),
        role=UserRole.OPERATOR.value,
        is_active=False,
        full_name="Former Operator",
    )
    db.add_all([admin, operator, developer, inactive_operator])
    db.commit()

    db.refresh(admin)
    db.refresh(operator)
    db.refresh(developer)
    db.refresh(inactive_operator)

    # Pre-create sessions
    admin_session, admin_token = create_session(db, admin)
    operator_session, operator_token = create_session(db, operator)
    developer_session, developer_token = create_session(db, developer)
    db.close()

    settings = get_settings()

    class TestEnvironment:
        def __init__(self):
            self.client = TestClient(app)
            self.db_factory = TestingSessionLocal
            self.settings = settings
            self.admin_id = admin.id
            self.operator_id = operator.id
            self.developer_id = developer.id
            self.inactive_operator_id = inactive_operator.id
            self.admin_auth = {
                "cookie": (settings.SESSION_COOKIE_NAME, admin_token),
                "csrf": admin_session.csrf_token,
            }
            self.operator_auth = {
                "cookie": (settings.SESSION_COOKIE_NAME, operator_token),
                "csrf": operator_session.csrf_token,
            }
            self.developer_auth = {
                "cookie": (settings.SESSION_COOKIE_NAME, developer_token),
                "csrf": developer_session.csrf_token,
            }

        def set_user(self, role: str):
            self.client.cookies.clear()
            if role == "ADMIN":
                self.client.cookies.set(*self.admin_auth["cookie"])
                self.client.headers["X-CSRF-Token"] = self.admin_auth["csrf"]
            elif role == "OPERATOR":
                self.client.cookies.set(*self.operator_auth["cookie"])
                self.client.headers["X-CSRF-Token"] = self.operator_auth["csrf"]
            elif role == "DEVELOPER":
                self.client.cookies.set(*self.developer_auth["cookie"])
                self.client.headers["X-CSRF-Token"] = self.developer_auth["csrf"]
            elif role == "ANONYMOUS":
                self.client.headers.pop("X-CSRF-Token", None)

    env = TestEnvironment()
    env.set_user("ADMIN")
    yield env

    app.dependency_overrides.clear()
    integrations_prometheus._custom_prometheus_client = None
    gate_orchestrator._custom_prometheus_client = None
    guard_orchestrator._custom_prometheus_client = None


def seed_snapshot(db_factory) -> str:
    """Helper to persist a trusted Flagsmith snapshot."""
    now = datetime.now(timezone.utc)
    snap_id = f"snap-test-{uuid4()}"

    feat_mv = FlagsmithFeature(id=1, name="search_v2", type="MULTIVARIATE", project=10)
    fs_mv = FlagsmithFeatureState(
        id=101,
        feature_id=1,
        feature_name="search_v2",
        enabled=True,
        environment_id=20,
        multivariate_allocations=[
            FlagsmithMultivariateAllocation(
                multivariate_feature_option_id=1,
                percentage_allocation=50.0,
                option_key="v2_engine",
            )
        ],
    )
    snapshot_model = FlagsmithConfigurationSnapshot(
        project_id=10,
        project_name="Platform",
        environment_id=20,
        environment_name="production",
        features=[feat_mv],
        feature_states=[fs_mv],
        fingerprint="f" * 64,
        completeness=FlagsmithSnapshotCompleteness.COMPLETE,
        issues=[],
        source_origin="https://api.flagsmith.com/api/v1",
        retrieved_at=now,
    )

    db = db_factory()
    record = FlagsmithSnapshotRecord(
        snapshot_id=snap_id,
        project_id=10,
        project_name="Platform",
        environment_id=20,
        environment_name="production",
        fingerprint=snapshot_model.fingerprint,
        completeness="COMPLETE",
        is_trusted=True,
        provenance="FLAGSMITH_LIVE",
        integration_id=1,
        features_count=1,
        feature_states_count=1,
        segments_count=0,
        feature_segments_count=0,
        issues=[],
        normalized_snapshot=snapshot_model.model_dump(mode="json"),
        retrieved_at=now,
        created_at=now,
    )
    db.add(record)
    db.commit()
    db.close()
    return snap_id


def create_test_rollout(test_env) -> str:
    """Helper to create a rollout via API using seeded snapshot."""
    snap_id = seed_snapshot(test_env.db_factory)
    test_env.set_user("ADMIN")
    resp = test_env.client.post(
        "/api/v1/rollouts/",
        json={"snapshot_id": snap_id, "feature_name": "search_v2"},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["rollout_id"]


# ── 1. Finding Deduplication and Guard Evaluation Integration ─────────────────

class TestInvestigationDeduplicationAndGuardIntegration:
    def test_guard_breach_creates_deduplicated_investigation(self, test_env) -> None:
        """When Guard assessment detects a breach, an investigation is created.
        Repeated evaluations with the same finding update the existing investigation
        (increment occurrence_count, update last_seen_at) rather than creating duplicates.
        """
        rollout_id = create_test_rollout(test_env)

        # Setup mock prometheus with elevated errors in treatment
        now = datetime.now(timezone.utc)
        now_ts = now.timestamp()

        def handler(request: httpx.Request) -> httpx.Response:
            q = request.url.params.get("query", "")
            if 'outcome="http_error"' in q or 'outcome="error"' in q:
                if 'variant="v2_engine"' in q:
                    return httpx.Response(200, json={"status": "success", "data": {"resultType": "vector", "result": [{"metric": {}, "value": [now_ts, "40"]}]}})
                return httpx.Response(200, json={"status": "success", "data": {"resultType": "vector", "result": []}})
            elif "requests_total" in q or "evaluations_total" in q:
                return httpx.Response(200, json={"status": "success", "data": {"resultType": "vector", "result": [{"metric": {}, "value": [now_ts, "100"]}]}})
            elif "duration_seconds_bucket" in q:
                return httpx.Response(200, json={"status": "success", "data": {"resultType": "vector", "result": [{"metric": {}, "value": [now_ts, "0.020"]}]}})
            return httpx.Response(200, json={"status": "success", "data": {"resultType": "vector", "result": [{"metric": {}, "value": [now_ts, "1"]}]}})

        mock_client = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://prometheus.local")
        integrations_prometheus._custom_prometheus_client = mock_client
        guard_orchestrator._custom_prometheus_client = mock_client

        test_env.client.post("/api/v1/integrations/prometheus/connect", json={"api_url": "http://prometheus.local"})

        # First evaluation cycle: window 1
        t0 = now - timedelta(minutes=6)
        t1 = now - timedelta(minutes=4)
        resp1 = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/guard/evaluate",
            json={"window_start": t0.isoformat(), "window_end": t1.isoformat()},
        )
        assert resp1.status_code == 200

        # Query investigations for this rollout
        inv_resp1 = test_env.client.get(f"/api/v1/rollouts/{rollout_id}/investigations")
        assert inv_resp1.status_code == 200
        inv_list1 = inv_resp1.json()
        assert len(inv_list1) >= 1

        first_inv = inv_list1[0]
        assert first_inv["status"] == "OPEN"
        assert first_inv["occurrence_count"] == 1
        first_id = first_inv["id"]
        first_seen_at = first_inv["first_seen_at"]
        last_seen_at_1 = first_inv["last_seen_at"]

        # Second evaluation cycle: window 2 (repeated breach)
        t2 = now - timedelta(minutes=2)
        resp2 = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/guard/evaluate",
            json={"window_start": t1.isoformat(), "window_end": t2.isoformat()},
        )
        assert resp2.status_code == 200

        # Query investigations again: verify NO duplicate record created, but updated in place
        inv_resp2 = test_env.client.get(f"/api/v1/rollouts/{rollout_id}/investigations")
        assert inv_resp2.status_code == 200
        inv_list2 = inv_resp2.json()

        # Must still have the exact same number of investigations
        assert len(inv_list2) == len(inv_list1)
        matched = next(inv for inv in inv_list2 if inv["id"] == first_id)
        assert matched["occurrence_count"] == 2
        assert matched["first_seen_at"] == first_seen_at
        assert matched["last_seen_at"] >= last_seen_at_1
        assert len(matched["evaluation_history"]) >= 2

    def test_resolved_investigation_reoccurrence_creates_new_open_investigation(self, test_env) -> None:
        """When an investigation is RESOLVED, and the same finding breaches again later,
        a new OPEN investigation is created because the previous one is closed.
        """
        rollout_id = create_test_rollout(test_env)

        # Create a manual investigation
        resp_create = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/investigations",
            json={
                "finding_key": "guard:test_metric:high_latency",
                "title": "High Latency Finding",
                "description": "Observed latency spike",
                "severity": "CRITICAL",
            },
        )
        assert resp_create.status_code == 201
        inv1 = resp_create.json()
        inv1_id = inv1["id"]

        # Resolve the investigation
        resp_resolve = test_env.client.patch(
            f"/api/v1/investigations/{inv1_id}",
            json={"status": "RESOLVED", "resolution_reason": "Scaled up replica pods"},
        )
        assert resp_resolve.status_code == 200
        assert resp_resolve.json()["status"] == "RESOLVED"

        # Now simulate same finding occurring again via manual creation
        resp_create_again = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/investigations",
            json={
                "finding_key": "guard:test_metric:high_latency",
                "title": "High Latency Finding Resurfaced",
                "description": "Latency spike observed again after scale down",
                "severity": "CRITICAL",
            },
        )
        assert resp_create_again.status_code == 201
        inv2 = resp_create_again.json()
        assert inv2["id"] != inv1_id
        assert inv2["status"] == "OPEN"

        # Both investigations exist in history
        list_resp = test_env.client.get(f"/api/v1/rollouts/{rollout_id}/investigations")
        assert list_resp.status_code == 200
        ids = [i["id"] for i in list_resp.json()]
        assert inv1_id in ids
        assert inv2["id"] in ids


# ── 2. Manual Investigation Creation API ──────────────────────────────────────

class TestManualInvestigationAPI:
    def test_admin_and_operator_can_create_manual_investigation(self, test_env) -> None:
        rollout_id = create_test_rollout(test_env)

        # Admin creates
        test_env.set_user("ADMIN")
        resp_admin = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/investigations",
            json={
                "finding_key": "manual:disk_fill",
                "title": "High Disk Usage",
                "description": "Log disk partition 85% full",
                "severity": "WARNING",
            },
        )
        assert resp_admin.status_code == 201
        data_admin = resp_admin.json()
        assert data_admin["title"] == "High Disk Usage"
        assert data_admin["created_by_username"] == "admin_user"

        # Operator creates
        test_env.set_user("OPERATOR")
        resp_op = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/investigations",
            json={
                "finding_key": "manual:memory_leak",
                "title": "Memory Growth Rate",
                "description": "Gradual RSS growth in worker pool",
                "severity": "WARNING",
            },
        )
        assert resp_op.status_code == 201
        data_op = resp_op.json()
        assert data_op["title"] == "Memory Growth Rate"
        assert data_op["created_by_username"] == "operator_user"

    def test_duplicate_active_finding_key_conflict_409(self, test_env) -> None:
        rollout_id = create_test_rollout(test_env)
        test_env.set_user("ADMIN")

        resp1 = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/investigations",
            json={
                "finding_key": "duplicate_check_key",
                "title": "First Creation",
                "description": "Description 1",
                "severity": "WARNING",
            },
        )
        assert resp1.status_code == 201

        # Second creation with identical active key must return 409 Conflict
        resp2 = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/investigations",
            json={
                "finding_key": "duplicate_check_key",
                "title": "Second Creation Attempt",
                "description": "Description 2",
                "severity": "CRITICAL",
            },
        )
        assert resp2.status_code == 409
        assert "already exists" in resp2.json()["detail"].lower()

    def test_developer_cannot_create_investigation_403(self, test_env) -> None:
        rollout_id = create_test_rollout(test_env)
        test_env.set_user("DEVELOPER")

        resp = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/investigations",
            json={
                "finding_key": "dev_attempt",
                "title": "Developer finding",
                "description": "Dev trying to create investigation",
                "severity": "INFORMATIONAL",
            },
        )
        assert resp.status_code == 403

    def test_unauthenticated_cannot_create_investigation_401(self, test_env) -> None:
        rollout_id = create_test_rollout(test_env)
        test_env.set_user("ANONYMOUS")

        resp = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/investigations",
            json={
                "finding_key": "anon_attempt",
                "title": "Anon finding",
                "description": "Unauthenticated attempt",
                "severity": "INFORMATIONAL",
            },
        )
        assert resp.status_code == 401


# ── 3. Investigation Assignment & Verification ────────────────────────────────

class TestInvestigationAssignment:
    def test_assign_to_operator_and_admin_succeeds(self, test_env) -> None:
        rollout_id = create_test_rollout(test_env)
        test_env.set_user("ADMIN")

        resp_create = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/investigations",
            json={
                "finding_key": "assign_test_1",
                "title": "Assignment Test",
                "description": "Testing assignee assignment",
                "severity": "WARNING",
            },
        )
        inv_id = resp_create.json()["id"]

        # Assign to Operator
        resp_assign_op = test_env.client.patch(
            f"/api/v1/investigations/{inv_id}",
            json={"assignee_id": test_env.operator_id},
        )
        assert resp_assign_op.status_code == 200
        assert resp_assign_op.json()["assignee_id"] == test_env.operator_id
        assert resp_assign_op.json()["assignee_username"] == "operator_user"

        # Reassign to Admin
        resp_assign_admin = test_env.client.patch(
            f"/api/v1/investigations/{inv_id}",
            json={"assignee_id": test_env.admin_id},
        )
        assert resp_assign_admin.status_code == 200
        assert resp_assign_admin.json()["assignee_id"] == test_env.admin_id
        assert resp_assign_admin.json()["assignee_username"] == "admin_user"

        # Unassign (set assignee_id to None / null)
        resp_unassign = test_env.client.patch(
            f"/api/v1/investigations/{inv_id}",
            json={"assignee_id": None},
        )
        assert resp_unassign.status_code == 200
        assert resp_unassign.json()["assignee_id"] is None
        assert resp_unassign.json()["assignee_username"] is None

    def test_assign_to_developer_rejected_400(self, test_env) -> None:
        rollout_id = create_test_rollout(test_env)
        test_env.set_user("ADMIN")

        resp_create = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/investigations",
            json={
                "finding_key": "assign_dev_test",
                "title": "Assign Dev Test",
                "description": "Testing dev assignment rejection",
                "severity": "WARNING",
            },
        )
        inv_id = resp_create.json()["id"]

        resp_dev = test_env.client.patch(
            f"/api/v1/investigations/{inv_id}",
            json={"assignee_id": test_env.developer_id},
        )
        assert resp_dev.status_code == 400
        assert "developer" in resp_dev.json()["detail"].lower()

    def test_assign_to_inactive_user_rejected_400(self, test_env) -> None:
        rollout_id = create_test_rollout(test_env)
        test_env.set_user("ADMIN")

        resp_create = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/investigations",
            json={
                "finding_key": "assign_inactive_test",
                "title": "Assign Inactive Test",
                "description": "Testing inactive user rejection",
                "severity": "WARNING",
            },
        )
        inv_id = resp_create.json()["id"]

        resp_inactive = test_env.client.patch(
            f"/api/v1/investigations/{inv_id}",
            json={"assignee_id": test_env.inactive_operator_id},
        )
        assert resp_inactive.status_code == 400
        assert "inactive" in resp_inactive.json()["detail"].lower()

    def test_assign_to_nonexistent_user_rejected_404(self, test_env) -> None:
        rollout_id = create_test_rollout(test_env)
        test_env.set_user("ADMIN")

        resp_create = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/investigations",
            json={
                "finding_key": "assign_nonexistent_test",
                "title": "Assign Nonexistent Test",
                "description": "Testing nonexistent user rejection",
                "severity": "WARNING",
            },
        )
        inv_id = resp_create.json()["id"]

        resp_nonexistent = test_env.client.patch(
            f"/api/v1/investigations/{inv_id}",
            json={"assignee_id": 999999},
        )
        assert resp_nonexistent.status_code == 404

    def test_developer_cannot_change_assignee_403(self, test_env) -> None:
        rollout_id = create_test_rollout(test_env)
        test_env.set_user("ADMIN")

        resp_create = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/investigations",
            json={
                "finding_key": "dev_assign_test",
                "title": "Dev Assign Attempt",
                "description": "Testing dev update forbidden",
                "severity": "WARNING",
            },
        )
        inv_id = resp_create.json()["id"]

        test_env.set_user("DEVELOPER")
        resp_update = test_env.client.patch(
            f"/api/v1/investigations/{inv_id}",
            json={"assignee_id": test_env.operator_id},
        )
        assert resp_update.status_code == 403


# ── 4. Investigation State Transitions ────────────────────────────────────────

class TestInvestigationStatusTransitions:
    def test_full_investigation_lifecycle_open_ack_investigating_resolved(self, test_env) -> None:
        """Verify proper state progression: OPEN -> ACKNOWLEDGED -> INVESTIGATING -> RESOLVED."""
        rollout_id = create_test_rollout(test_env)
        test_env.set_user("OPERATOR")

        resp_create = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/investigations",
            json={
                "finding_key": "lifecycle_flow_1",
                "title": "Lifecycle Flow 1",
                "description": "Testing full flow",
                "severity": "CRITICAL",
            },
        )
        inv_id = resp_create.json()["id"]
        assert resp_create.json()["status"] == "OPEN"

        # Acknowledge
        resp_ack = test_env.client.patch(
            f"/api/v1/investigations/{inv_id}",
            json={"status": "ACKNOWLEDGED"},
        )
        assert resp_ack.status_code == 200
        assert resp_ack.json()["status"] == "ACKNOWLEDGED"

        # Move to Investigating
        resp_inv = test_env.client.patch(
            f"/api/v1/investigations/{inv_id}",
            json={"status": "INVESTIGATING"},
        )
        assert resp_inv.status_code == 200
        assert resp_inv.json()["status"] == "INVESTIGATING"

        # Resolve
        resp_res = test_env.client.patch(
            f"/api/v1/investigations/{inv_id}",
            json={"status": "RESOLVED", "resolution_reason": "Root cause identified and patched"},
        )
        assert resp_res.status_code == 200
        data_res = resp_res.json()
        assert data_res["status"] == "RESOLVED"
        assert data_res["resolution_reason"] == "Root cause identified and patched"
        assert data_res["resolved_at"] is not None

    def test_dismiss_investigation_with_reason(self, test_env) -> None:
        """Verify dismissing directly from OPEN or ACKNOWLEDGED."""
        rollout_id = create_test_rollout(test_env)
        test_env.set_user("ADMIN")

        resp_create = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/investigations",
            json={
                "finding_key": "dismiss_test_1",
                "title": "Dismiss Test",
                "description": "Testing dismissal",
                "severity": "INFO",
            },
        )
        inv_id = resp_create.json()["id"]

        resp_dismiss = test_env.client.patch(
            f"/api/v1/investigations/{inv_id}",
            json={"status": "DISMISSED", "resolution_reason": "Known test artifact in non-prod"},
        )
        assert resp_dismiss.status_code == 200
        data = resp_dismiss.json()
        assert data["status"] == "DISMISSED"
        assert data["dismissal_reason"] == "Known test artifact in non-prod"
        assert data["dismissed_at"] is not None

    def test_invalid_investigation_transition_returns_400(self, test_env) -> None:
        rollout_id = create_test_rollout(test_env)
        test_env.set_user("ADMIN")

        resp_create = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/investigations",
            json={
                "finding_key": "invalid_trans_1",
                "title": "Invalid Transition Test",
                "description": "Testing invalid transition error",
                "severity": "WARNING",
            },
        )
        inv_id = resp_create.json()["id"]

        # Resolve first
        test_env.client.patch(
            f"/api/v1/investigations/{inv_id}",
            json={"status": "RESOLVED", "resolution_reason": "Done"},
        )

        # Attempt to move RESOLVED -> OPEN
        resp_invalid = test_env.client.patch(
            f"/api/v1/investigations/{inv_id}",
            json={"status": "OPEN"},
        )
        assert resp_invalid.status_code == 400
        detail_lower = str(resp_invalid.json().get("detail", "")).lower()
        assert "cannot move from 'resolved' to 'open'" in detail_lower or "invalid status transition" in detail_lower

    def test_developer_cannot_change_investigation_status_403(self, test_env) -> None:
        rollout_id = create_test_rollout(test_env)
        test_env.set_user("ADMIN")

        resp_create = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/investigations",
            json={
                "finding_key": "dev_status_change",
                "title": "Dev Status Change",
                "description": "Testing dev status update forbidden",
                "severity": "WARNING",
            },
        )
        inv_id = resp_create.json()["id"]

        test_env.set_user("DEVELOPER")
        resp_ack = test_env.client.patch(
            f"/api/v1/investigations/{inv_id}",
            json={"status": "ACKNOWLEDGED"},
        )
        assert resp_ack.status_code == 403


# ── 5. Investigation Notes ───────────────────────────────────────────────────

class TestInvestigationNotes:
    def test_developer_operator_and_admin_can_add_and_view_notes(self, test_env) -> None:
        """Verify all roles (including DEVELOPER) can add notes to investigations.
        Notes are append-only with authorship, timestamp, and role preserved.
        """
        rollout_id = create_test_rollout(test_env)
        test_env.set_user("ADMIN")

        resp_create = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/investigations",
            json={
                "finding_key": "notes_test_1",
                "title": "Notes Collaboration Test",
                "description": "Testing collaborative notes",
                "severity": "WARNING",
            },
        )
        inv_id = resp_create.json()["id"]

        # Developer adds note
        test_env.set_user("DEVELOPER")
        resp_note_dev = test_env.client.post(
            f"/api/v1/investigations/{inv_id}/notes",
            json={"content": "Developer investigated logs: stack trace points to timeout in db query."},
        )
        assert resp_note_dev.status_code == 201
        note_dev = resp_note_dev.json()
        assert note_dev["author_username"] == "developer_user"
        assert note_dev["author_role"] == "DEVELOPER"
        assert "stack trace" in note_dev["content"]

        # Operator adds note
        test_env.set_user("OPERATOR")
        resp_note_op = test_env.client.post(
            f"/api/v1/investigations/{inv_id}/notes",
            json={"content": "Operator checked database connection pool: high utilization observed."},
        )
        assert resp_note_op.status_code == 201
        note_op = resp_note_op.json()
        assert note_op["author_username"] == "operator_user"
        assert note_op["author_role"] == "OPERATOR"

        # Admin adds note
        test_env.set_user("ADMIN")
        resp_note_admin = test_env.client.post(
            f"/api/v1/investigations/{inv_id}/notes",
            json={"content": "Admin approved temporary pool size increase from 20 to 50."},
        )
        assert resp_note_admin.status_code == 201
        note_admin = resp_note_admin.json()
        assert note_admin["author_username"] == "admin_user"
        assert note_admin["author_role"] == "ADMIN"

        # Developer reads notes
        test_env.set_user("DEVELOPER")
        resp_list = test_env.client.get(f"/api/v1/investigations/{inv_id}/notes")
        assert resp_list.status_code == 200
        notes = resp_list.json()
        assert len(notes) == 3
        assert notes[0]["author_role"] == "DEVELOPER"
        assert notes[1]["author_role"] == "OPERATOR"
        assert notes[2]["author_role"] == "ADMIN"

    def test_empty_or_whitespace_note_rejected_400(self, test_env) -> None:
        rollout_id = create_test_rollout(test_env)
        test_env.set_user("ADMIN")

        resp_create = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/investigations",
            json={
                "finding_key": "empty_note_test",
                "title": "Empty Note Test",
                "description": "Testing empty note rejection",
                "severity": "WARNING",
            },
        )
        inv_id = resp_create.json()["id"]

        # Empty string
        resp_empty = test_env.client.post(
            f"/api/v1/investigations/{inv_id}/notes",
            json={"content": ""},
        )
        assert resp_empty.status_code in (400, 422)

        # Whitespace-only string
        resp_whitespace = test_env.client.post(
            f"/api/v1/investigations/{inv_id}/notes",
            json={"content": "   \n\t   "},
        )
        assert resp_whitespace.status_code in (400, 422)
        detail_str = str(resp_whitespace.json().get("detail", "")).lower()
        assert "blank or whitespace-only" in detail_str or "empty" in detail_str

    def test_note_exceeding_max_length_rejected_422(self, test_env) -> None:
        rollout_id = create_test_rollout(test_env)
        test_env.set_user("ADMIN")

        resp_create = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/investigations",
            json={
                "finding_key": "long_note_test",
                "title": "Long Note Test",
                "description": "Testing long note rejection",
                "severity": "WARNING",
            },
        )
        inv_id = resp_create.json()["id"]

        resp_long = test_env.client.post(
            f"/api/v1/investigations/{inv_id}/notes",
            json={"content": "A" * 4001},
        )
        assert resp_long.status_code == 422

    def test_unauthenticated_cannot_add_note_401(self, test_env) -> None:
        rollout_id = create_test_rollout(test_env)
        test_env.set_user("ADMIN")

        resp_create = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/investigations",
            json={
                "finding_key": "unauth_note_test",
                "title": "Unauth Note Test",
                "description": "Testing unauth note rejection",
                "severity": "WARNING",
            },
        )
        inv_id = resp_create.json()["id"]

        test_env.set_user("ANONYMOUS")
        resp_anon = test_env.client.post(
            f"/api/v1/investigations/{inv_id}/notes",
            json={"content": "Anonymous note attempt"},
        )
        assert resp_anon.status_code == 401


# ── 6. Rollout Lifecycle Management ──────────────────────────────────────────

class TestRolloutLifecycleTransitions:
    def test_happy_path_lifecycle_progression(self, test_env) -> None:
        """Verify DRAFT -> GATE_EVALUATED -> ACTIVE -> PAUSED -> ACTIVE -> SUCCESSFULLY_COMPLETED."""
        rollout_id = create_test_rollout(test_env)
        test_env.set_user("OPERATOR")

        # Initial state is DRAFT
        get_resp = test_env.client.get(f"/api/v1/rollouts/{rollout_id}")
        assert get_resp.json()["status"] == "DRAFT"

        # DRAFT -> GATE_EVALUATED
        resp1 = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/lifecycle",
            json={"target_state": "GATE_EVALUATED", "reason": "Pre-deployment checks passed"},
        )
        assert resp1.status_code == 200
        assert resp1.json()["current_state"] == "GATE_EVALUATED"

        # GATE_EVALUATED -> ACTIVE
        resp2 = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/lifecycle",
            json={"target_state": "ACTIVE", "reason": "Beginning traffic ramp"},
        )
        assert resp2.status_code == 200
        assert resp2.json()["current_state"] == "ACTIVE"

        # ACTIVE -> PAUSED
        resp3 = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/lifecycle",
            json={"target_state": "PAUSED", "reason": "Investigating transient metric deviation"},
        )
        assert resp3.status_code == 200
        assert resp3.json()["current_state"] == "PAUSED"

        # PAUSED -> ACTIVE
        resp4 = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/lifecycle",
            json={"target_state": "ACTIVE", "reason": "Transient cleared, resuming rollout"},
        )
        assert resp4.status_code == 200
        assert resp4.json()["current_state"] == "ACTIVE"

        # ACTIVE -> SUCCESSFULLY_COMPLETED
        resp5 = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/lifecycle",
            json={"target_state": "SUCCESSFULLY_COMPLETED", "reason": "100% soak period concluded with zero breaches"},
        )
        assert resp5.status_code == 200
        assert resp5.json()["current_state"] == "SUCCESSFULLY_COMPLETED"

    def test_terminal_states_cannot_transition_further(self, test_env) -> None:
        """Terminal states: SUCCESSFULLY_COMPLETED, STOPPED, ROLLED_BACK, CANCELLED.
        Attempting any transition from a terminal state must return 400 Bad Request.
        """
        for terminal_target in ["SUCCESSFULLY_COMPLETED", "STOPPED", "ROLLED_BACK", "CANCELLED"]:
            rollout_id = create_test_rollout(test_env)
            test_env.set_user("ADMIN")

            if terminal_target == "CANCELLED":
                # DRAFT -> CANCELLED
                res = test_env.client.post(
                    f"/api/v1/rollouts/{rollout_id}/lifecycle",
                    json={"target_state": "CANCELLED", "reason": "Cancelled before launch"},
                )
                assert res.status_code == 200
            elif terminal_target in ("STOPPED", "ROLLED_BACK", "SUCCESSFULLY_COMPLETED"):
                # DRAFT -> GATE_EVALUATED -> ACTIVE -> terminal
                test_env.client.post(
                    f"/api/v1/rollouts/{rollout_id}/lifecycle",
                    json={"target_state": "GATE_EVALUATED", "reason": "gate"},
                )
                test_env.client.post(
                    f"/api/v1/rollouts/{rollout_id}/lifecycle",
                    json={"target_state": "ACTIVE", "reason": "active"},
                )
                res = test_env.client.post(
                    f"/api/v1/rollouts/{rollout_id}/lifecycle",
                    json={"target_state": terminal_target, "reason": f"Transition to {terminal_target}"},
                )
                assert res.status_code == 200

            # Now verify terminal state is locked: attempting transition to ACTIVE returns 400
            attempt_resp = test_env.client.post(
                f"/api/v1/rollouts/{rollout_id}/lifecycle",
                json={"target_state": "ACTIVE", "reason": "Attempting illegal revive"},
            )
            assert attempt_resp.status_code == 400
            assert "terminal state" in attempt_resp.json()["detail"].lower()

    def test_invalid_lifecycle_transition_rejected_400(self, test_env) -> None:
        """DRAFT cannot transition directly to ACTIVE without GATE_EVALUATED."""
        rollout_id = create_test_rollout(test_env)
        test_env.set_user("ADMIN")

        resp = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/lifecycle",
            json={"target_state": "ACTIVE", "reason": "Attempting bypass"},
        )
        assert resp.status_code == 400
        detail_lower = str(resp.json().get("detail", "")).lower()
        assert "cannot move from 'draft' to 'active'" in detail_lower or "cannot transition" in detail_lower

    def test_developer_cannot_transition_lifecycle_403(self, test_env) -> None:
        rollout_id = create_test_rollout(test_env)
        test_env.set_user("DEVELOPER")

        resp = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/lifecycle",
            json={"target_state": "GATE_EVALUATED", "reason": "Developer trying to transition"},
        )
        assert resp.status_code == 403

    def test_all_roles_can_view_lifecycle_history(self, test_env) -> None:
        """Verify ADMIN, OPERATOR, DEVELOPER can all query GET /api/v1/rollouts/{id}/lifecycle."""
        rollout_id = create_test_rollout(test_env)
        test_env.set_user("OPERATOR")

        # Perform two transitions
        test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/lifecycle",
            json={"target_state": "GATE_EVALUATED", "reason": "gate passed"},
        )
        test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/lifecycle",
            json={"target_state": "ACTIVE", "reason": "rollout activated"},
        )

        for role in ["ADMIN", "OPERATOR", "DEVELOPER"]:
            test_env.set_user(role)
            resp = test_env.client.get(f"/api/v1/rollouts/{rollout_id}/lifecycle")
            assert resp.status_code == 200
            history = resp.json()
            assert len(history) == 2
            assert history[0]["from_state"] == "DRAFT"
            assert history[0]["to_state"] == "GATE_EVALUATED"
            assert history[1]["from_state"] == "GATE_EVALUATED"
            assert history[1]["to_state"] == "ACTIVE"


# ── 7. System Decoupling Verification ────────────────────────────────────────

class TestSystemDecoupling:
    def test_guard_evaluation_does_not_mutate_rollout_lifecycle(self, test_env) -> None:
        """Guard evaluation (even with critical breach) must not mutate rollout status."""
        rollout_id = create_test_rollout(test_env)
        test_env.set_user("ADMIN")

        # Set rollout to ACTIVE
        test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/lifecycle",
            json={"target_state": "GATE_EVALUATED", "reason": "gate"},
        )
        test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/lifecycle",
            json={"target_state": "ACTIVE", "reason": "active"},
        )

        # Configure mock prometheus with breach
        now = datetime.now(timezone.utc)
        now_ts = now.timestamp()

        def handler(request: httpx.Request) -> httpx.Response:
            q = request.url.params.get("query", "")
            if 'outcome="http_error"' in q or 'outcome="error"' in q:
                return httpx.Response(200, json={"status": "success", "data": {"resultType": "vector", "result": [{"metric": {}, "value": [now_ts, "50"]}]}})
            elif "requests_total" in q or "evaluations_total" in q:
                return httpx.Response(200, json={"status": "success", "data": {"resultType": "vector", "result": [{"metric": {}, "value": [now_ts, "100"]}]}})
            return httpx.Response(200, json={"status": "success", "data": {"resultType": "vector", "result": [{"metric": {}, "value": [now_ts, "1"]}]}})

        mock_client = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://prometheus.local")
        integrations_prometheus._custom_prometheus_client = mock_client
        guard_orchestrator._custom_prometheus_client = mock_client
        test_env.client.post("/api/v1/integrations/prometheus/connect", json={"api_url": "http://prometheus.local"})

        t0 = now - timedelta(minutes=5)
        t1 = now
        eval_resp = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/guard/evaluate",
            json={"window_start": t0.isoformat(), "window_end": t1.isoformat()},
        )
        assert eval_resp.status_code == 200
        assert eval_resp.json()["assessment"]["overall_status"] in ("AT_RISK", "CRITICAL")

        # Verify rollout status is STILL ACTIVE (not automatically stopped or rolled back)
        rollout_resp = test_env.client.get(f"/api/v1/rollouts/{rollout_id}")
        assert rollout_resp.status_code == 200
        assert rollout_resp.json()["status"] == "ACTIVE"

    def test_investigation_resolution_does_not_mutate_rollout_lifecycle(self, test_env) -> None:
        """Resolving or dismissing an investigation must not alter rollout lifecycle status."""
        rollout_id = create_test_rollout(test_env)
        test_env.set_user("ADMIN")

        resp_inv = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/investigations",
            json={
                "finding_key": "decouple_test",
                "title": "Decouple Test",
                "description": "Testing decoupling",
                "severity": "WARNING",
            },
        )
        inv_id = resp_inv.json()["id"]

        # Resolve investigation
        test_env.client.patch(
            f"/api/v1/investigations/{inv_id}",
            json={"status": "RESOLVED", "resolution_reason": "Resolved manually"},
        )

        # Rollout status must still be DRAFT
        rollout_resp = test_env.client.get(f"/api/v1/rollouts/{rollout_id}")
        assert rollout_resp.json()["status"] == "DRAFT"


# ── 8. Chronicle Audit Event Verification ─────────────────────────────────────

class TestChronicleAuditEvents:
    def test_all_milestone2_chronicle_events_recorded_without_pii(self, test_env) -> None:
        """Verify that all investigation actions and lifecycle transitions emit Chronicle events
        and strictly comply with Chronicle PII policies (no top-level user_id/identity/email).
        """
        rollout_id = create_test_rollout(test_env)
        test_env.set_user("ADMIN")

        # 1. Manual investigation created
        res_create = test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/investigations",
            json={
                "finding_key": "chronicle_audit_key",
                "title": "Chronicle Audit Finding",
                "description": "Verifying chronicle trail",
                "severity": "CRITICAL",
            },
        )
        inv_id = res_create.json()["id"]

        # 2. Acknowledged
        test_env.client.patch(
            f"/api/v1/investigations/{inv_id}",
            json={"status": "ACKNOWLEDGED"},
        )

        # 3. Assigned
        test_env.client.patch(
            f"/api/v1/investigations/{inv_id}",
            json={"assignee_id": test_env.operator_id},
        )

        # 4. Status changed to INVESTIGATING
        test_env.client.patch(
            f"/api/v1/investigations/{inv_id}",
            json={"status": "INVESTIGATING"},
        )

        # 5. Note added
        test_env.set_user("DEVELOPER")
        test_env.client.post(
            f"/api/v1/investigations/{inv_id}/notes",
            json={"content": "Developer note for chronicle verification."},
        )

        # 6. Resolved
        test_env.set_user("OPERATOR")
        test_env.client.patch(
            f"/api/v1/investigations/{inv_id}",
            json={"status": "RESOLVED", "resolution_reason": "Fixed"},
        )

        # 7. Rollout lifecycle transition
        test_env.client.post(
            f"/api/v1/rollouts/{rollout_id}/lifecycle",
            json={"target_state": "GATE_EVALUATED", "reason": "Gate evaluation verified"},
        )

        # Inspect Chronicle repository in database
        repo = ChronicleRepository(test_env.db_factory)
        events = repo.list_events(rollout_id=rollout_id, limit=500)

        recorded_types = {e.event_type.value for e in events}
        expected_types = {
            EventType.INVESTIGATION_CREATED.value,
            EventType.INVESTIGATION_ACKNOWLEDGED.value,
            EventType.INVESTIGATION_ASSIGNED.value,
            EventType.INVESTIGATION_STATUS_CHANGED.value,
            EventType.INVESTIGATION_NOTE_ADDED.value,
            EventType.INVESTIGATION_RESOLVED.value,
            EventType.ROLLOUT_LIFECYCLE_TRANSITION.value,
        }
        for expected in expected_types:
            assert expected in recorded_types, f"Missing expected Chronicle event: {expected}"

        # Verify PII policy on all payloads: no prohibited keys
        prohibited_keys = {"user_id", "email", "identity"}
        for event in events:
            for key in event.payload.keys():
                assert key.lower() not in prohibited_keys, (
                    f"Prohibited PII key '{key}' found in Chronicle event {event.event_type.value}"
                )
