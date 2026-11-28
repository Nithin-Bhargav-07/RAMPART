"""Comprehensive tests for Snapshot Provenance, Environment Safety Policies, and E2E Database Isolation.

Verifies:
1. Live capture provenance assignment and integration linkage.
2. Synthetic fixture defaults and structural completeness decoupling.
3. Production and staging rejection of synthetic snapshots (HTTP 422).
4. Development/testing acceptance of complete synthetic snapshots.
5. Unknown environment conservative rejection (HTTP 422).
6. Command Center health differentiation between live and synthetic snapshots.
7. Historical migration defaults (existing records default to SYNTHETIC_FIXTURE).
8. Strict E2E database isolation enforcement.
"""

from __future__ import annotations

import os
import sqlite3
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth.models import AdminUser, UserRole
from app.auth.security import create_session, hash_password
from app.config import get_settings
from app.database import Base, get_db
from app.integrations.flagsmith.db_models import FlagsmithIntegration, FlagsmithSnapshotRecord
from app.integrations.flagsmith.models import (
    FlagsmithConfigurationSnapshot,
    FlagsmithFeature,
    FlagsmithFeatureState,
    FlagsmithSnapshotCompleteness,
    SnapshotProvenance,
)
from app.command_center.service import CommandCenterService
from app.main import create_app
from app.rollouts.db_models import RolloutRecord
from app.rollouts.safety import (
    EnvironmentTier,
    classify_environment,
    validate_snapshot_eligibility_for_environment,
)


@pytest.fixture
def sample_feature() -> FlagsmithFeature:
    return FlagsmithFeature(
        id=1,
        name="test_feature_toggle",
        type="FLAG",
        default_enabled=False,
        initial_value=None,
        description="Test flag",
        project=1,
    )


@pytest.fixture
def sample_feature_state() -> FlagsmithFeatureState:
    return FlagsmithFeatureState(
        id=10,
        feature_id=1,
        feature_name="test_feature_toggle",
        enabled=True,
        value=None,
        environment_id=100,
        version=1,
        live_from=datetime.now(timezone.utc),
    )


@pytest.fixture
def complete_synthetic_snapshot(
    sample_feature: FlagsmithFeature,
    sample_feature_state: FlagsmithFeatureState,
) -> FlagsmithConfigurationSnapshot:
    return FlagsmithConfigurationSnapshot(
        project_id=1,
        project_name="TestProject",
        environment_id=100,
        environment_name="development",
        features=[sample_feature],
        feature_states=[sample_feature_state],
        source_origin="https://api.flagsmith.com/api/v1",
        retrieved_at=datetime.now(timezone.utc),
        completeness=FlagsmithSnapshotCompleteness.COMPLETE,
        issues=[],
        fingerprint="dummysha256fingerprint1234567890abcdef1234567890abcdef1234567890abcdef",
        # Notice: defaults to SYNTHETIC_FIXTURE
    )


@pytest.fixture
def api_test_setup():
    """Sets up an isolated SQLite in-memory database with test users and app client."""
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

    admin = AdminUser(
        username="safety_admin",
        password_hash=hash_password("AdminPass123!"),
        role=UserRole.ADMIN,
        is_active=True,
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)

    admin_session, admin_token = create_session(db, admin)
    cookies = {settings.SESSION_COOKIE_NAME: admin_token}
    headers = {"X-CSRF-Token": admin_session.csrf_token}

    yield {
        "client": client,
        "db": db,
        "cookies": cookies,
        "headers": headers,
    }
    db.close()


class TestSnapshotProvenanceDefaults:
    def test_synthetic_fixture_defaults(self, complete_synthetic_snapshot: FlagsmithConfigurationSnapshot) -> None:
        """Verify model defaults to SYNTHETIC_FIXTURE with no integration_id."""
        assert complete_synthetic_snapshot.provenance == SnapshotProvenance.SYNTHETIC_FIXTURE
        assert complete_synthetic_snapshot.integration_id is None
        assert complete_synthetic_snapshot.is_complete is True
        assert complete_synthetic_snapshot.is_live_provenance is False

    def test_live_provenance_explicit(
        self,
        sample_feature: FlagsmithFeature,
        sample_feature_state: FlagsmithFeatureState,
    ) -> None:
        """Verify FLAGSMITH_LIVE provenance can be set and is distinguished from synthetic."""
        live_snap = FlagsmithConfigurationSnapshot(
            project_id=1,
            project_name="TestProject",
            environment_id=100,
            environment_name="production",
            features=[sample_feature],
            feature_states=[sample_feature_state],
            source_origin="https://api.flagsmith.com/api/v1",
            retrieved_at=datetime.now(timezone.utc),
            completeness=FlagsmithSnapshotCompleteness.COMPLETE,
            issues=[],
            fingerprint="dummysha256fingerprint1234567890abcdef1234567890abcdef1234567890abcdef",
            provenance=SnapshotProvenance.FLAGSMITH_LIVE,
            integration_id=42,
        )
        assert live_snap.provenance == SnapshotProvenance.FLAGSMITH_LIVE
        assert live_snap.integration_id == 42
        assert live_snap.is_complete is True
        assert live_snap.is_live_provenance is True


class TestEnvironmentClassificationAndEligibility:
    def test_environment_classification(self) -> None:
        """Verify environment classification into safety tiers."""
        assert classify_environment("production") == EnvironmentTier.PRODUCTION
        assert classify_environment("PROD") == EnvironmentTier.PRODUCTION
        assert classify_environment("prod") == EnvironmentTier.PRODUCTION
        assert classify_environment("live") == EnvironmentTier.PRODUCTION

        assert classify_environment("staging") == EnvironmentTier.STAGING
        assert classify_environment("STAGE") == EnvironmentTier.STAGING
        assert classify_environment("preprod") == EnvironmentTier.STAGING
        assert classify_environment("uat") == EnvironmentTier.STAGING

        assert classify_environment("development") == EnvironmentTier.DEVELOPMENT
        assert classify_environment("dev") == EnvironmentTier.DEVELOPMENT
        assert classify_environment("test") == EnvironmentTier.DEVELOPMENT
        assert classify_environment("testing") == EnvironmentTier.DEVELOPMENT
        assert classify_environment("local") == EnvironmentTier.DEVELOPMENT

        assert classify_environment("unknown_custom_tier") == EnvironmentTier.UNKNOWN
        assert classify_environment("beta") == EnvironmentTier.UNKNOWN

    def test_production_rejects_synthetic_snapshot(self) -> None:
        """Verify production environment strictly rejects synthetic snapshots."""
        ok, reason = validate_snapshot_eligibility_for_environment(
            snapshot_provenance=SnapshotProvenance.SYNTHETIC_FIXTURE.value,
            is_complete=True,
            environment_name="production",
            snapshot_id="snap-test",
        )
        assert ok is False
        assert reason is not None
        assert "Production environments require a configuration snapshot with verified live Flagsmith provenance" in reason

    def test_staging_rejects_synthetic_snapshot(self) -> None:
        """Verify staging environment rejects synthetic snapshots by default."""
        ok, reason = validate_snapshot_eligibility_for_environment(
            snapshot_provenance=SnapshotProvenance.SYNTHETIC_FIXTURE.value,
            is_complete=True,
            environment_name="staging",
            snapshot_id="snap-test",
        )
        assert ok is False
        assert reason is not None
        assert "Staging environments require a configuration snapshot with verified live Flagsmith provenance" in reason

    def test_development_accepts_synthetic_snapshot(self) -> None:
        """Verify development/testing environments accept complete synthetic snapshots."""
        for env in ["development", "dev", "test", "testing", "local"]:
            ok, reason = validate_snapshot_eligibility_for_environment(
                snapshot_provenance=SnapshotProvenance.SYNTHETIC_FIXTURE.value,
                is_complete=True,
                environment_name=env,
                snapshot_id="snap-test",
            )
            assert ok is True
            assert reason is None

    def test_unknown_environment_rejects_synthetic_snapshot(self) -> None:
        """Verify unverified/unknown environments conservatively reject synthetic snapshots."""
        ok, reason = validate_snapshot_eligibility_for_environment(
            snapshot_provenance=SnapshotProvenance.SYNTHETIC_FIXTURE.value,
            is_complete=True,
            environment_name="custom_cloud_region",
            snapshot_id="snap-test",
        )
        assert ok is False
        assert reason is not None
        assert "not an explicitly recognized development or testing environment" in reason

    def test_incomplete_snapshot_rejected_everywhere(self) -> None:
        """Verify incomplete snapshots are rejected regardless of provenance or environment."""
        ok, reason = validate_snapshot_eligibility_for_environment(
            snapshot_provenance=SnapshotProvenance.FLAGSMITH_LIVE.value,
            is_complete=False,
            environment_name="development",
            snapshot_id="snap-test",
        )
        assert ok is False
        assert "incomplete" in reason.lower()

    def test_live_snapshot_accepted_in_all_environments(self) -> None:
        """Verify live Flagsmith snapshots are accepted in production, staging, and development."""
        for env in ["production", "staging", "development", "custom_cloud_region"]:
            ok, reason = validate_snapshot_eligibility_for_environment(
                snapshot_provenance=SnapshotProvenance.FLAGSMITH_LIVE.value,
                is_complete=True,
                environment_name=env,
                snapshot_id="snap-test",
            )
            assert ok is True
            assert reason is None


class TestRolloutCreationProvenanceEnforcement:
    def test_production_rollout_creation_blocked_with_synthetic_snapshot(
        self,
        api_test_setup: dict,
        complete_synthetic_snapshot: FlagsmithConfigurationSnapshot,
    ) -> None:
        """Verify POST /api/v1/rollouts/ returns HTTP 422 when attempting to create a production rollout from a synthetic snapshot."""
        client = api_test_setup["client"]
        db = api_test_setup["db"]
        cookies = api_test_setup["cookies"]
        headers = api_test_setup["headers"]

        snap_id = "snap-test-synthetic-prod"
        prod_snap = FlagsmithConfigurationSnapshot(
            project_id=1,
            project_name="TestProject",
            environment_id=100,
            environment_name="production",
            features=complete_synthetic_snapshot.features,
            feature_states=complete_synthetic_snapshot.feature_states,
            source_origin="https://api.flagsmith.com/api/v1",
            retrieved_at=datetime.now(timezone.utc),
            completeness=FlagsmithSnapshotCompleteness.COMPLETE,
            issues=[],
            fingerprint="0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
            provenance=SnapshotProvenance.SYNTHETIC_FIXTURE,
        )
        record = FlagsmithSnapshotRecord(
            snapshot_id=snap_id,
            project_id=1,
            project_name="TestProject",
            environment_id=100,
            environment_name="production",
            fingerprint="0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
            completeness="COMPLETE",
            is_trusted=True,
            provenance=SnapshotProvenance.SYNTHETIC_FIXTURE.value,
            integration_id=None,
            features_count=1,
            feature_states_count=1,
            segments_count=0,
            feature_segments_count=0,
            issues=[],
            normalized_snapshot=prod_snap.model_dump(mode="json"),
            retrieved_at=datetime.now(timezone.utc),
        )
        db.add(record)
        db.commit()

        resp = client.post(
            "/api/v1/rollouts/",
            cookies=cookies,
            headers=headers,
            json={
                "feature_name": "test_feature_toggle",
                "snapshot_id": snap_id,
                "canary_percentage": 10.0,
                "minimum_traffic_per_window": 100,
            },
        )
        assert resp.status_code == 422
        assert "Production environments require a configuration snapshot with verified live Flagsmith provenance" in resp.json()["detail"]

    def test_staging_rollout_creation_blocked_with_synthetic_snapshot(
        self,
        api_test_setup: dict,
        complete_synthetic_snapshot: FlagsmithConfigurationSnapshot,
    ) -> None:
        """Verify POST /api/v1/rollouts/ returns HTTP 422 when attempting to create a staging rollout from a synthetic snapshot."""
        client = api_test_setup["client"]
        db = api_test_setup["db"]
        cookies = api_test_setup["cookies"]
        headers = api_test_setup["headers"]

        snap_id = "snap-test-synthetic-staging"
        staging_snap = FlagsmithConfigurationSnapshot(
            project_id=1,
            project_name="TestProject",
            environment_id=100,
            environment_name="staging",
            features=complete_synthetic_snapshot.features,
            feature_states=complete_synthetic_snapshot.feature_states,
            source_origin="https://api.flagsmith.com/api/v1",
            retrieved_at=datetime.now(timezone.utc),
            completeness=FlagsmithSnapshotCompleteness.COMPLETE,
            issues=[],
            fingerprint="0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
            provenance=SnapshotProvenance.SYNTHETIC_FIXTURE,
        )
        record = FlagsmithSnapshotRecord(
            snapshot_id=snap_id,
            project_id=1,
            project_name="TestProject",
            environment_id=100,
            environment_name="staging",
            fingerprint="0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
            completeness="COMPLETE",
            is_trusted=True,
            provenance=SnapshotProvenance.SYNTHETIC_FIXTURE.value,
            integration_id=None,
            features_count=1,
            feature_states_count=1,
            segments_count=0,
            feature_segments_count=0,
            issues=[],
            normalized_snapshot=staging_snap.model_dump(mode="json"),
            retrieved_at=datetime.now(timezone.utc),
        )
        db.add(record)
        db.commit()

        resp = client.post(
            "/api/v1/rollouts/",
            cookies=cookies,
            headers=headers,
            json={
                "feature_name": "test_feature_toggle",
                "snapshot_id": snap_id,
                "canary_percentage": 10.0,
                "minimum_traffic_per_window": 100,
            },
        )
        assert resp.status_code == 422
        assert "Staging environments require a configuration snapshot with verified live Flagsmith provenance" in resp.json()["detail"]

    def test_development_rollout_creation_allowed_with_synthetic_snapshot(
        self,
        api_test_setup: dict,
        complete_synthetic_snapshot: FlagsmithConfigurationSnapshot,
    ) -> None:
        """Verify POST /api/v1/rollouts/ succeeds for development environments with synthetic snapshots."""
        client = api_test_setup["client"]
        db = api_test_setup["db"]
        cookies = api_test_setup["cookies"]
        headers = api_test_setup["headers"]

        snap_id = "snap-test-synthetic-dev"
        record = FlagsmithSnapshotRecord(
            snapshot_id=snap_id,
            project_id=1,
            project_name="TestProject",
            environment_id=100,
            environment_name="development",
            fingerprint="0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
            completeness="COMPLETE",
            is_trusted=True,
            provenance=SnapshotProvenance.SYNTHETIC_FIXTURE.value,
            integration_id=None,
            features_count=1,
            feature_states_count=1,
            segments_count=0,
            feature_segments_count=0,
            issues=[],
            normalized_snapshot=complete_synthetic_snapshot.model_dump(mode="json"),
            retrieved_at=datetime.now(timezone.utc),
        )
        db.add(record)
        db.commit()

        resp = client.post(
            "/api/v1/rollouts/",
            cookies=cookies,
            headers=headers,
            json={
                "feature_name": "test_feature_toggle",
                "snapshot_id": snap_id,
                "canary_percentage": 10.0,
                "minimum_traffic_per_window": 100,
            },
        )
        assert resp.status_code == 201
        created = resp.json()
        assert created["feature_name"] == "test_feature_toggle"
        assert created["environment"] == "development"

    def test_production_rollout_creation_allowed_with_live_snapshot(
        self,
        api_test_setup: dict,
        complete_synthetic_snapshot: FlagsmithConfigurationSnapshot,
    ) -> None:
        """Verify POST /api/v1/rollouts/ succeeds for production when snapshot has verified FLAGSMITH_LIVE provenance."""
        client = api_test_setup["client"]
        db = api_test_setup["db"]
        cookies = api_test_setup["cookies"]
        headers = api_test_setup["headers"]

        snap_id = "snap-test-live-prod"
        live_prod_snap = FlagsmithConfigurationSnapshot(
            project_id=1,
            project_name="TestProject",
            environment_id=100,
            environment_name="production",
            features=complete_synthetic_snapshot.features,
            feature_states=complete_synthetic_snapshot.feature_states,
            source_origin="https://api.flagsmith.com/api/v1",
            retrieved_at=datetime.now(timezone.utc),
            completeness=FlagsmithSnapshotCompleteness.COMPLETE,
            issues=[],
            fingerprint="0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
            provenance=SnapshotProvenance.FLAGSMITH_LIVE,
            integration_id=1,
        )
        record = FlagsmithSnapshotRecord(
            snapshot_id=snap_id,
            project_id=1,
            project_name="TestProject",
            environment_id=100,
            environment_name="production",
            fingerprint="0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
            completeness="COMPLETE",
            is_trusted=True,
            provenance=SnapshotProvenance.FLAGSMITH_LIVE.value,
            integration_id=1,
            features_count=1,
            feature_states_count=1,
            segments_count=0,
            feature_segments_count=0,
            issues=[],
            normalized_snapshot=live_prod_snap.model_dump(mode="json"),
            retrieved_at=datetime.now(timezone.utc),
        )
        db.add(record)
        db.commit()

        resp = client.post(
            "/api/v1/rollouts/",
            cookies=cookies,
            headers=headers,
            json={
                "feature_name": "test_feature_toggle",
                "snapshot_id": snap_id,
                "canary_percentage": 10.0,
                "minimum_traffic_per_window": 100,
            },
        )
        assert resp.status_code == 201
        created = resp.json()
        assert created["feature_name"] == "test_feature_toggle"
        assert created["environment"] == "production"


class TestCommandCenterHealthDifferentiation:
    def test_synthetic_snapshot_does_not_imply_live_flagsmith_health(
        self,
        api_test_setup: dict,
        complete_synthetic_snapshot: FlagsmithConfigurationSnapshot,
    ) -> None:
        """Verify Command Center does not claim healthy live evidence when only synthetic snapshot exists."""
        db = api_test_setup["db"]

        # Insert Flagsmith integration in CONNECTED status
        integration = FlagsmithIntegration(
            singleton_lock=1,
            api_url="https://api.flagsmith.com/api/v1",
            encrypted_master_api_key="encrypted_fake_key",
            master_api_key_last_four="1234",
            status="CONNECTED",
            selected_project_id=1,
            selected_project_name="TestProject",
            selected_environment_id=100,
            selected_environment_name="production",
            updated_at=datetime.now(timezone.utc),
        )
        db.add(integration)

        # Insert SYNTHETIC snapshot
        record = FlagsmithSnapshotRecord(
            snapshot_id="snap-cmd-center-synthetic",
            project_id=1,
            project_name="TestProject",
            environment_id=100,
            environment_name="production",
            fingerprint="0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
            completeness="COMPLETE",
            is_trusted=True,
            provenance=SnapshotProvenance.SYNTHETIC_FIXTURE.value,
            integration_id=None,
            features_count=1,
            feature_states_count=1,
            segments_count=0,
            feature_segments_count=0,
            issues=[],
            normalized_snapshot=complete_synthetic_snapshot.model_dump(mode="json"),
            retrieved_at=datetime.now(timezone.utc),
        )
        db.add(record)
        db.commit()

        from app.api.v1.rollouts import _get_chronicle_repo

        repo = _get_chronicle_repo(db)
        summary = CommandCenterService.get_summary(db=db, chronicle_repo=repo)

        # Flagsmith health must NOT report has_trusted_evidence == True because it is synthetic!
        assert summary.flagsmith_health.has_trusted_evidence is False
        # The provenance field must explicitly identify the synthetic snapshot so the
        # UI can render a non-production badge instead of implying live evidence.
        assert (
            summary.flagsmith_health.latest_snapshot_provenance
            == SnapshotProvenance.SYNTHETIC_FIXTURE.value
        )

        # Recommendations should include synchronizing a live snapshot
        recs = CommandCenterService.get_recommended_actions(db=db, user_role="ADMIN")
        rec_ids = [r.id for r in recs]
        assert "rec-flagsmith-synthetic" in rec_ids


class TestHistoricalMigrationDefaults:
    def test_db_record_defaults_to_synthetic_fixture(self, api_test_setup: dict) -> None:
        """Verify FlagsmithSnapshotRecord has server/column default of SYNTHETIC_FIXTURE."""
        db = api_test_setup["db"]
        rec = FlagsmithSnapshotRecord(
            snapshot_id="snap-legacy-default-test",
            project_id=1,
            project_name="Legacy",
            environment_id=1,
            environment_name="production",
            fingerprint="hash123",
            completeness="COMPLETE",
            is_trusted=True,
            normalized_snapshot={},
            retrieved_at=datetime.now(timezone.utc),
        )
        db.add(rec)
        db.commit()
        db.refresh(rec)
        assert rec.provenance == "SYNTHETIC_FIXTURE"
        assert rec.integration_id is None


class TestAlembicMigrationBackfill:
    """Exercise the real Alembic 0007 migration against a pre-0007 legacy row."""

    def test_upgrade_0007_backfills_legacy_rows_to_synthetic_fixture(
        self, tmp_path: Path
    ) -> None:
        project_root = Path(__file__).resolve().parent.parent
        db_path = tmp_path / "legacy_provenance.db"
        database_url = f"sqlite:///{db_path}"
        env = {**os.environ, "DATABASE_URL": database_url}

        upgrade_0006 = subprocess.run(
            ["alembic", "upgrade", "0006"],
            cwd=str(project_root),
            env=env,
            capture_output=True,
            text=True,
        )
        assert upgrade_0006.returncode == 0, upgrade_0006.stderr

        # Insert a row shaped like a pre-provenance record.
        con = sqlite3.connect(db_path)
        con.execute(
            """
            INSERT INTO flagsmith_snapshots (
                snapshot_id, project_id, project_name, environment_id,
                environment_name, fingerprint, completeness, is_trusted,
                features_count, feature_states_count, segments_count,
                feature_segments_count, issues, normalized_snapshot,
                retrieved_at, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "snap-legacy-pre-0007",
                1,
                "Legacy Project",
                1,
                "production",
                "a" * 64,
                "COMPLETE",
                1,
                1,
                1,
                0,
                0,
                "[]",
                "{}",
                datetime.now(timezone.utc).isoformat(),
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        con.commit()
        con.close()

        upgrade_0007 = subprocess.run(
            ["alembic", "upgrade", "0007"],
            cwd=str(project_root),
            env=env,
            capture_output=True,
            text=True,
        )
        assert upgrade_0007.returncode == 0, upgrade_0007.stderr

        con = sqlite3.connect(db_path)
        row = con.execute(
            "SELECT provenance, integration_id FROM flagsmith_snapshots WHERE snapshot_id = ?",
            ("snap-legacy-pre-0007",),
        ).fetchone()
        con.close()

        assert row is not None
        assert row[0] == "SYNTHETIC_FIXTURE"
        assert row[1] is None


class TestE2EDatabaseIsolationRules:
    def test_e2e_isolation_blocks_missing_env_var(self) -> None:
        """Verify browser test runner logic raises RuntimeError if RAMPART_E2E_DATABASE_URL is not provided."""
        from scripts.verify_stage3_browser import enforce_e2e_database_isolation

        orig = os.environ.get("RAMPART_E2E_DATABASE_URL")
        try:
            if "RAMPART_E2E_DATABASE_URL" in os.environ:
                del os.environ["RAMPART_E2E_DATABASE_URL"]
            with pytest.raises(RuntimeError, match="RAMPART_E2E_DATABASE_URL environment variable is required"):
                enforce_e2e_database_isolation(backend_ready_target=None)
        finally:
            if orig:
                os.environ["RAMPART_E2E_DATABASE_URL"] = orig

    def test_e2e_isolation_blocks_rampart_db(self) -> None:
        """Verify browser test runner logic raises RuntimeError if pointed to rampart.db."""
        from scripts.verify_stage3_browser import enforce_e2e_database_isolation

        orig = os.environ.get("RAMPART_E2E_DATABASE_URL")
        try:
            os.environ["RAMPART_E2E_DATABASE_URL"] = "sqlite:///./rampart.db"
            with pytest.raises(RuntimeError, match="points to the persistent development database"):
                enforce_e2e_database_isolation(backend_ready_target="./rampart.db")
        finally:
            if orig:
                os.environ["RAMPART_E2E_DATABASE_URL"] = orig
            else:
                os.environ.pop("RAMPART_E2E_DATABASE_URL", None)

    def test_e2e_isolation_blocks_backend_running_on_rampart_db(self) -> None:
        """Verify browser test runner raises RuntimeError if backend reports it is connected to rampart.db."""
        from scripts.verify_stage3_browser import enforce_e2e_database_isolation

        orig = os.environ.get("RAMPART_E2E_DATABASE_URL")
        try:
            os.environ["RAMPART_E2E_DATABASE_URL"] = "sqlite:///./rampart_e2e_isolated.db"
            with pytest.raises(RuntimeError, match="Backend process is running against"):
                enforce_e2e_database_isolation(backend_ready_target="./rampart.db")
        finally:
            if orig:
                os.environ["RAMPART_E2E_DATABASE_URL"] = orig
            else:
                os.environ.pop("RAMPART_E2E_DATABASE_URL", None)

    def test_stage2_isolation_blocks_missing_env_var(self) -> None:
        """Stage 2 must refuse to run without an explicit isolated database."""
        from scripts.verify_stage2_browser import enforce_e2e_database_isolation

        orig = os.environ.get("RAMPART_E2E_DATABASE_URL")
        try:
            os.environ.pop("RAMPART_E2E_DATABASE_URL", None)
            with pytest.raises(RuntimeError, match="RAMPART_E2E_DATABASE_URL environment variable is required"):
                enforce_e2e_database_isolation(backend_ready_target=None)
        finally:
            if orig:
                os.environ["RAMPART_E2E_DATABASE_URL"] = orig
            else:
                os.environ.pop("RAMPART_E2E_DATABASE_URL", None)

    def test_stage2_isolation_blocks_rampart_db(self) -> None:
        """Stage 2 must refuse to target the persistent development database."""
        from scripts.verify_stage2_browser import enforce_e2e_database_isolation

        orig = os.environ.get("RAMPART_E2E_DATABASE_URL")
        try:
            os.environ["RAMPART_E2E_DATABASE_URL"] = "sqlite:///./rampart.db"
            with pytest.raises(RuntimeError, match="points to the persistent development database"):
                enforce_e2e_database_isolation(backend_ready_target="./rampart.db")
        finally:
            if orig:
                os.environ["RAMPART_E2E_DATABASE_URL"] = orig
            else:
                os.environ.pop("RAMPART_E2E_DATABASE_URL", None)

    def test_stage2_isolation_copies_fixture_to_distinct_path(self, tmp_path: Path) -> None:
        """Stage 2 copies the fixture instead of mutating rampart.db in place."""
        from scripts.verify_stage2_browser import prepare_isolated_database

        source = tmp_path / "rampart.db"
        source.write_bytes(b"fixture-bytes")
        target = tmp_path / "rampart_stage2_isolated.db"

        result = prepare_isolated_database(
            f"sqlite:///{target}",
            source_db=source,
        )

        assert Path(result) == target
        assert target.read_bytes() == b"fixture-bytes"
        assert source.read_bytes() == b"fixture-bytes"
