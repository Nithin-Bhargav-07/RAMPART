"""Focused test suite for Milestone 4: Rollout Detail endpoints and verification.

Tests:
1. GET /api/v1/rollouts/{rollout_id}/flagsmith context with a linked snapshot.
2. GET /api/v1/rollouts/{rollout_id}/flagsmith context with missing or unlinked snapshot.
3. GET /api/v1/rollouts/{rollout_id}/flagsmith for nonexistent rollout (404).
4. GET /api/v1/rollouts/{rollout_id}/chronicle alias returns timeline events matching /timeline.
5. RBAC enforcement: Developer, Operator, and Admin can view rollout detail endpoints; unauthenticated is 401.
"""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth.models import AdminUser, UserRole
from app.auth.security import create_session, hash_password
from app.config import get_settings
from app.database import Base, get_db
from app.integrations.flagsmith.db_models import FlagsmithSnapshotRecord
from app.main import create_app
from app.rollouts.db_models import RolloutRecord
from rampart.chronicle.models import EventType, EvidenceKind
from rampart.chronicle.repository import ChronicleRepository


@pytest.fixture
def detail_test_setup():
    """Sets up an isolated SQLite in-memory database with test users and rollout."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    app = create_app()

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    settings = get_settings()

    db = TestingSessionLocal()

    # Create users
    admin = AdminUser(
        username="detail_admin",
        password_hash=hash_password("AdminPass123!"),
        role=UserRole.ADMIN,
        is_active=True,
    )
    operator = AdminUser(
        username="detail_operator",
        password_hash=hash_password("OperatorPass123!"),
        role=UserRole.OPERATOR,
        is_active=True,
    )
    developer = AdminUser(
        username="detail_developer",
        password_hash=hash_password("DevPass123!"),
        role=UserRole.DEVELOPER,
        is_active=True,
    )
    db.add_all([admin, operator, developer])
    db.commit()
    db.refresh(admin)
    db.refresh(operator)
    db.refresh(developer)

    # Sessions
    admin_session, admin_token = create_session(db, admin)
    operator_session, operator_token = create_session(db, operator)
    developer_session, developer_token = create_session(db, developer)
    admin_csrf = admin_session.csrf_token
    operator_csrf = operator_session.csrf_token
    developer_csrf = developer_session.csrf_token
    db.commit()

    now = datetime.now(timezone.utc)

    # Snapshot
    snap = FlagsmithSnapshotRecord(
        snapshot_id="snap-test-1",
        project_id=101,
        project_name="CheckoutPlatform",
        environment_id=202,
        environment_name="production",
        fingerprint="a" * 64,
        completeness="COMPLETE",
        is_trusted=True,
        features_count=1,
        feature_states_count=1,
        segments_count=0,
        feature_segments_count=0,
        issues=[],
        normalized_snapshot={
            "features": [
                {
                    "id": 55,
                    "name": "cart_express_checkout",
                    "type": "MULTIVARIATE",
                    "default_enabled": True,
                    "initial_value": "standard",
                    "description": "Express checkout flow",
                    "multivariate_options": [
                        {"id": 1, "type": "STRING", "value": "variant_a", "default_percentage_allocation": 50.0},
                        {"id": 2, "type": "STRING", "value": "variant_b", "default_percentage_allocation": 50.0},
                    ],
                }
            ],
            "feature_states": [
                {
                    "id": 99,
                    "feature_id": 55,
                    "enabled": True,
                    "value": "standard",
                    "version": 2,
                    "version_uuid": "uuid-1234",
                    "live_from": now.isoformat(),
                    "multivariate_allocations": [
                        {"multivariate_feature_option_id": 1, "percentage_allocation": 50.0},
                        {"multivariate_feature_option_id": 2, "percentage_allocation": 50.0},
                    ],
                }
            ],
            "segments": [],
            "feature_segments": [],
        },
        retrieved_at=now,
    )
    db.add(snap)

    # Rollout 1: with snapshot
    r1 = RolloutRecord(
        rollout_id="rollout-detail-1",
        feature_name="cart_express_checkout",
        environment="production",
        experiment_id="exp-1",
        snapshot_id="snap-test-1",
        status="ACTIVE",
        is_experiment=True,
        rollout_type="MULTIVARIATE",
        control_variant="control",
        treatment_variants=["variant_a", "variant_b"],
        variant_allocations=[
            {"variant": "control", "percentage": 0.0},
            {"variant": "variant_a", "percentage": 50.0},
            {"variant": "variant_b", "percentage": 50.0},
        ],
        guard_policy={"thresholds": {"error_rate": 0.05}},
        required_metrics=["error_rate"],
        minimum_traffic_per_window=100,
        config_version="1.0.0",
        config_fingerprint="b" * 64,
        last_guard_status="HEALTHY",
        last_guard_recommendation="PROCEED",
        last_guard_assessment={
            "overall_status": "HEALTHY",
            "recommendation": "PROCEED",
            "sample_counts": {"control": 100, "variant_a": 520, "variant_b": 510},
        },
        created_at=now,
        updated_at=now,
    )

    # Rollout 2: unlinked snapshot
    r2 = RolloutRecord(
        rollout_id="rollout-detail-2",
        feature_name="unlinked_toggle",
        environment="staging",
        experiment_id="exp-2",
        snapshot_id=None,
        status="DRAFT",
        is_experiment=False,
        rollout_type="BOOLEAN_TOGGLE",
        control_variant="control",
        treatment_variants=["treatment"],
        variant_allocations=[],
        guard_policy={},
        required_metrics=[],
        minimum_traffic_per_window=50,
        config_version="1.0.0",
        config_fingerprint="c" * 64,
        created_at=now,
        updated_at=now,
    )
    db.add_all([r1, r2])
    db.commit()

    # Append chronicle event for r1
    chronicle_repo = ChronicleRepository(session_factory=TestingSessionLocal)
    chronicle_repo.append_event(
        event_type=EventType.ROLLOUT_CREATED,
        environment="production",
        feature_name="cart_express_checkout",
        source_component="rollouts_api",
        evidence_kind=EvidenceKind.SYSTEM_GENERATED,
        payload={"rollout_id": "rollout-detail-1", "feature_name": "cart_express_checkout"},
        experiment_id="exp-1",
        rollout_id="rollout-detail-1",
        event_timestamp=now,
    )

    db.close()

    return {
        "client": client,
        "admin_cookie": {settings.SESSION_COOKIE_NAME: admin_token},
        "operator_cookie": {settings.SESSION_COOKIE_NAME: operator_token},
        "developer_cookie": {settings.SESSION_COOKIE_NAME: developer_token},
        "admin_headers": {"X-CSRF-Token": admin_csrf},
        "operator_headers": {"X-CSRF-Token": operator_csrf},
        "developer_headers": {"X-CSRF-Token": developer_csrf},
        "TestingSessionLocal": TestingSessionLocal,
    }


def test_get_rollout_flagsmith_context_linked(detail_test_setup):
    """Verifies that Flagsmith context returns full feature, state, and allocations when snapshot is linked."""
    client = detail_test_setup["client"]
    cookies = detail_test_setup["developer_cookie"]

    res = client.get("/api/v1/rollouts/rollout-detail-1/flagsmith", cookies=cookies)
    assert res.status_code == 200
    data = res.json()

    assert data["rollout_id"] == "rollout-detail-1"
    assert data["has_snapshot"] is True
    assert data["is_trusted"] is True
    assert data["project_name"] == "CheckoutPlatform"
    assert data["environment_name"] == "production"
    assert data["feature"]["name"] == "cart_express_checkout"
    assert data["feature"]["type"] == "MULTIVARIATE"
    assert data["feature_state"]["enabled"] is True
    assert len(data["configured_allocations"]) == 3
    assert data["observed_distribution"] == {"control": 100, "variant_a": 520, "variant_b": 510}
    assert "flagsmith.com" in data["flagsmith_url"]


def test_get_rollout_flagsmith_context_unlinked(detail_test_setup):
    """Verifies honest unavailable state when rollout has no linked snapshot."""
    client = detail_test_setup["client"]
    cookies = detail_test_setup["developer_cookie"]

    res = client.get("/api/v1/rollouts/rollout-detail-2/flagsmith", cookies=cookies)
    assert res.status_code == 200
    data = res.json()

    assert data["rollout_id"] == "rollout-detail-2"
    assert data["has_snapshot"] is False
    assert data["feature"] is None
    assert data["feature_state"] is None


def test_get_rollout_flagsmith_context_not_found(detail_test_setup):
    """Verifies 404 when rollout ID does not exist."""
    client = detail_test_setup["client"]
    cookies = detail_test_setup["operator_cookie"]

    res = client.get("/api/v1/rollouts/nonexistent-rollout-id/flagsmith", cookies=cookies)
    assert res.status_code == 404


def test_get_rollout_chronicle_alias_and_timeline(detail_test_setup):
    """Verifies that /chronicle and /timeline return identical timeline events."""
    client = detail_test_setup["client"]
    cookies = detail_test_setup["developer_cookie"]

    timeline_res = client.get("/api/v1/rollouts/rollout-detail-1/timeline", cookies=cookies)
    chronicle_res = client.get("/api/v1/rollouts/rollout-detail-1/chronicle", cookies=cookies)

    assert timeline_res.status_code == 200
    assert chronicle_res.status_code == 200

    timeline_data = timeline_res.json()
    chronicle_data = chronicle_res.json()

    assert len(timeline_data) == len(chronicle_data)
    assert len(timeline_data) >= 1
    assert timeline_data[0]["event_type"] == "ROLLOUT_CREATED"
    assert chronicle_data[0]["event_type"] == "ROLLOUT_CREATED"


def test_rollout_endpoints_rbac_unauthenticated_rejected(detail_test_setup):
    """Verifies that unauthenticated requests to detail endpoints return 401."""
    client = detail_test_setup["client"]

    res1 = client.get("/api/v1/rollouts/rollout-detail-1/flagsmith")
    assert res1.status_code == 401

    res2 = client.get("/api/v1/rollouts/rollout-detail-1/timeline")
    assert res2.status_code == 401

    res3 = client.get("/api/v1/rollouts/rollout-detail-1/chronicle")
    assert res3.status_code == 401


def test_rollout_insufficient_evidence_and_no_investigations(detail_test_setup):
    """Verifies handling of rollout with insufficient evidence and 0 investigations."""
    client = detail_test_setup["client"]
    cookies = detail_test_setup["developer_cookie"]
    TestingSessionLocal = detail_test_setup["TestingSessionLocal"]

    db = TestingSessionLocal()
    now = datetime.now(timezone.utc)
    r3 = RolloutRecord(
        rollout_id="rollout-detail-3",
        feature_name="low_traffic_feature",
        environment="production",
        experiment_id="exp-3",
        status="ACTIVE",
        is_experiment=True,
        rollout_type="CANARY",
        control_variant="control",
        treatment_variants=["treatment"],
        variant_allocations=[
            {"variant": "control", "percentage": 90.0},
            {"variant": "treatment", "percentage": 10.0},
        ],
        guard_policy={},
        required_metrics=["error_rate"],
        minimum_traffic_per_window=1000,
        config_version="1.0.0",
        config_fingerprint="d" * 64,
        last_guard_status="INSUFFICIENT_EVIDENCE",
        last_guard_recommendation="HOLD",
        last_guard_assessment={
            "overall_status": "INSUFFICIENT_EVIDENCE",
            "evidence_quality": "INSUFFICIENT",
            "recommendation": "HOLD",
            "sample_counts": {"control": 12, "treatment": 2},
            "metric_evaluations": [
                {
                    "metric_name": "error_rate",
                    "severity": "INSUFFICIENT_EVIDENCE",
                    "control_value": None,
                    "treatment_value": None,
                    "absolute_difference": None,
                    "relative_difference": None,
                }
            ],
        },
        created_at=now,
        updated_at=now,
    )
    db.add(r3)
    db.commit()
    db.close()

    # Get rollout
    res = client.get("/api/v1/rollouts/rollout-detail-3", cookies=cookies)
    assert res.status_code == 200
    data = res.json()
    assert data["last_guard_status"] == "INSUFFICIENT_EVIDENCE"
    assert data["evidence_quality"] == "INSUFFICIENT"

    # Verify no investigations
    invs_res = client.get("/api/v1/rollouts/rollout-detail-3/investigations", cookies=cookies)
    assert invs_res.status_code == 200
    assert invs_res.json() == []


def test_rollout_with_multiple_findings_and_notes(detail_test_setup):
    """Verifies rollout with multiple findings and collaborative operator/developer notes."""
    client = detail_test_setup["client"]
    dev_cookies = detail_test_setup["developer_cookie"]
    op_cookies = detail_test_setup["operator_cookie"]
    TestingSessionLocal = detail_test_setup["TestingSessionLocal"]

    from app.investigations.db_models import InvestigationRecord

    db = TestingSessionLocal()
    now = datetime.now(timezone.utc)
    inv1 = InvestigationRecord(
        investigation_id="inv-mult-1",
        rollout_id="rollout-detail-1",
        finding_key="guard:error_rate:spike",
        title="Payment Error Rate Breach",
        description="Spike in 5xx responses on treatment variant.",
        severity="CRITICAL",
        status="OPEN",
        first_seen_at=now,
        last_seen_at=now,
        occurrence_count=3,
        evaluation_history=[],
    )
    inv2 = InvestigationRecord(
        investigation_id="inv-mult-2",
        rollout_id="rollout-detail-1",
        finding_key="guard:latency:elevated",
        title="Elevated P99 Latency",
        description="P99 latency slightly above baseline.",
        severity="WARNING",
        status="ACKNOWLEDGED",
        first_seen_at=now,
        last_seen_at=now,
        occurrence_count=1,
        evaluation_history=[],
    )
    db.add_all([inv1, inv2])
    db.commit()
    db.close()

    # Developer can view findings
    list_res = client.get("/api/v1/rollouts/rollout-detail-1/investigations", cookies=dev_cookies)
    assert list_res.status_code == 200
    invs = list_res.json()
    assert len(invs) == 2

    # Developer can post note
    note_res = client.post(
        "/api/v1/investigations/inv-mult-1/notes",
        json={"content": "Root cause might be database lock contention during checkout."},
        cookies=dev_cookies,
        headers=detail_test_setup["developer_headers"],
    )
    assert note_res.status_code == 201

    # Developer cannot transition status (403)
    dev_patch = client.patch(
        "/api/v1/investigations/inv-mult-1",
        json={"status": "RESOLVED", "resolution_reason": "Closed by dev"},
        cookies=dev_cookies,
        headers=detail_test_setup["developer_headers"],
    )
    assert dev_patch.status_code == 403

    # Operator can transition status to RESOLVED
    op_patch = client.patch(
        "/api/v1/investigations/inv-mult-1",
        json={"status": "RESOLVED", "resolution_reason": "Database connection pool resized, latency normalised."},
        cookies=op_cookies,
        headers=detail_test_setup["operator_headers"],
    )
    assert op_patch.status_code == 200
    assert op_patch.json()["status"] == "RESOLVED"
    assert op_patch.json()["resolution_reason"] == "Database connection pool resized, latency normalised."


def test_completed_rollout_terminal_state_rbac(detail_test_setup):
    """Verifies that completed rollouts in terminal state reject further transitions."""
    client = detail_test_setup["client"]
    op_cookies = detail_test_setup["operator_cookie"]
    dev_cookies = detail_test_setup["developer_cookie"]
    TestingSessionLocal = detail_test_setup["TestingSessionLocal"]

    db = TestingSessionLocal()
    now = datetime.now(timezone.utc)
    r_completed = RolloutRecord(
        rollout_id="rollout-detail-completed",
        feature_name="completed_promo_banner",
        environment="production",
        experiment_id="exp-comp",
        status="SUCCESSFULLY_COMPLETED",
        is_experiment=False,
        rollout_type="BOOLEAN_TOGGLE",
        control_variant="control",
        treatment_variants=["treatment"],
        variant_allocations=[],
        guard_policy={},
        required_metrics=[],
        minimum_traffic_per_window=100,
        config_version="1.0.0",
        config_fingerprint="e" * 64,
        created_at=now,
        updated_at=now,
    )
    db.add(r_completed)
    db.commit()
    db.close()

    # Developer cannot transition (403)
    dev_res = client.post(
        "/api/v1/rollouts/rollout-detail-completed/lifecycle",
        json={"target_state": "ACTIVE", "reason": "Attempt resume by dev"},
        cookies=dev_cookies,
        headers=detail_test_setup["developer_headers"],
    )
    assert dev_res.status_code == 403

    # Operator transition on terminal state is rejected with 400
    op_res = client.post(
        "/api/v1/rollouts/rollout-detail-completed/lifecycle",
        json={"target_state": "ACTIVE", "reason": "Attempt resume by op"},
        cookies=op_cookies,
        headers=detail_test_setup["operator_headers"],
    )
    assert op_res.status_code == 400

