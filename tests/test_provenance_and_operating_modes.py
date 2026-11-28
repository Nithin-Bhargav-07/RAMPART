"""Tests for RAMPART Data Provenance and Operating Mode Correction.

Validates the six core guarantees required by Phase 5:
1. Synthetic snapshots cannot appear as verified live production.
2. Synthetic Guard assessments do not contribute to live health metrics.
3. Historical test records are excluded from operational counts.
4. Unknown provenance is never silently classified as live.
5. Rollout Detail and Command Center display consistent provenance.
6. Existing Chronicle records remain accessible and integrity verification still works.
"""

from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone
from typing import Generator
from unittest.mock import MagicMock

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.command_center.service import CommandCenterService
from app.config import Settings
from app.database import Base, create_db_engine
from app.integrations.flagsmith.db_models import FlagsmithSnapshotRecord
from app.investigations.db_models import InvestigationRecord
from app.rollouts.db_models import GuardStateRecord, RolloutRecord
from app.rollouts.provenance import (
    EvidenceKind,
    OperatingMode,
    ProvenanceClassification,
    classify_rollout_provenance,
)
from app.api.v1.rollouts import _serialize_rollout
from rampart.chronicle.models import EventType, EvidenceKind as ChronicleEvidenceKind
from rampart.chronicle.repository import ChronicleRepository
from rampart.chronicle.verifier import IntegrityVerifier


@pytest.fixture
def isolated_db_session() -> Generator[Session, None, None]:
    """Isolated in-memory SQLite database session with all schemas created."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)


@pytest.fixture
def mock_chronicle_repo() -> ChronicleRepository:
    """Mock ChronicleRepository returning empty event streams for summary tests."""
    repo = MagicMock(spec=ChronicleRepository)
    repo.list_events.return_value = []
    return repo


class TestDataProvenanceAndOperatingModes:
    """Test suite covering Phase 5 requirements."""

    def test_1_synthetic_snapshot_cannot_appear_as_verified_live_production(
        self, isolated_db_session: Session
    ) -> None:
        """Synthetic snapshots must never be classified as LIVE, even with environment='production'."""
        db = isolated_db_session

        # 1. Store a synthetic snapshot labeled with environment_name="production"
        snap = FlagsmithSnapshotRecord(
            snapshot_id="snap-prod-synthetic",
            project_id=1,
            project_name="CheckoutPlatform",
            environment_id=1,
            environment_name="production",
            fingerprint="fp-synth-1",
            completeness="COMPLETE",
            is_trusted=True,
            provenance="SYNTHETIC_FIXTURE",
            integration_id=None,
            features_count=1,
            feature_states_count=1,
            segments_count=0,
            feature_segments_count=0,
            issues=[],
            normalized_snapshot={"features": [{"name": "checkout_banner"}]},
            retrieved_at=datetime.now(timezone.utc),
        )
        db.add(snap)

        # 2. Store an active rollout labeled environment="production"
        rollout = RolloutRecord(
            rollout_id="rollout-complete-evidence",
            feature_name="checkout_banner",
            environment="production",
            experiment_id="exp-1",
            snapshot_id="snap-prod-synthetic",
            status="ACTIVE",
            rollout_type="BOOLEAN_TOGGLE",
            control_variant="control",
            treatment_variants=["treatment"],
            variant_allocations=[{"variant": "control", "percentage": 50}],
            guard_policy={},
            required_metrics=["error_rate"],
            minimum_traffic_per_window=100,
            config_version="1.0.0",
            config_fingerprint="fp-1",
            last_gate_status="READY",
            last_guard_status="HEALTHY",
            last_guard_assessment={
                "overall_status": "HEALTHY",
                "sample_counts": {"control": 1000, "treatment": 1000},
            },
        )
        db.add(rollout)
        db.commit()

        # 3. Classify provenance
        prov = classify_rollout_provenance(rollout, db)

        assert prov.is_live_provenance is False
        assert prov.is_synthetic is True
        assert prov.provenance_classification == ProvenanceClassification.DEMO.value
        assert prov.gate_evidence_kind == EvidenceKind.SIMULATED.value
        assert prov.guard_evidence_kind == EvidenceKind.SIMULATED.value

        # 4. API serialization verification
        serialized = _serialize_rollout(rollout, db)
        assert serialized.is_live_provenance is False
        assert serialized.is_synthetic is True
        assert serialized.provenance_classification == "DEMO"
        assert serialized.gate_evidence_kind == "SIMULATED"
        assert serialized.guard_evidence_kind == "SIMULATED"

    def test_2_synthetic_guard_assessments_do_not_contribute_to_live_health(
        self, isolated_db_session: Session, mock_chronicle_repo: ChronicleRepository
    ) -> None:
        """Synthetic Guard assessments on demo rollouts must not pollute operational health counts."""
        db = isolated_db_session

        snap = FlagsmithSnapshotRecord(
            snapshot_id="snap-prod-demo",
            project_id=1,
            project_name="DemoProject",
            environment_id=1,
            environment_name="production",
            fingerprint="fp-demo",
            completeness="COMPLETE",
            is_trusted=True,
            provenance="SYNTHETIC_FIXTURE",
            normalized_snapshot={},
            retrieved_at=datetime.now(timezone.utc),
        )
        db.add(snap)

        # Active demo rollout with CRITICAL Guard breach
        rollout = RolloutRecord(
            rollout_id="rollout-multiple-findings",
            feature_name="recommendation_carousel",
            environment="production",
            experiment_id="exp-demo",
            snapshot_id="snap-prod-demo",
            status="ACTIVE",
            treatment_variants=["treatment"],
            variant_allocations=[{"variant": "control", "percentage": 90}],
            guard_policy={},
            required_metrics=["error_rate"],
            last_guard_status="CRITICAL",
            last_guard_assessment={
                "overall_status": "CRITICAL",
                "sample_counts": {"control": 2000, "treatment": 2000},
            },
        )
        db.add(rollout)

        # Investigation linked to this demo rollout
        inv = InvestigationRecord(
            investigation_id="inv-demo-1",
            rollout_id="rollout-multiple-findings",
            finding_key="guard:http_error_rate:crit_breach",
            title="Severe Error Rate Surge",
            description="Simulated finding",
            severity="CRITICAL",
            status="OPEN",
            first_seen_at=datetime.now(timezone.utc),
            last_seen_at=datetime.now(timezone.utc),
        )
        db.add(inv)
        db.commit()

        # Query Command Center summary
        summary = CommandCenterService.get_summary(db, mock_chronicle_repo)

        # Operational active rollouts count must be 0 (demo rollouts excluded)
        assert summary.active_rollouts_count == 0
        # Operational needs_attention_count must be 0 (synthetic findings excluded)
        assert summary.needs_attention_count == 0
        # Demo counts are clearly isolated and segregated
        assert summary.demo_rollouts_count == 1
        assert summary.demo_attention_count == 1
        assert summary.total_rollouts_count == 1

    def test_3_historical_test_records_are_excluded_from_operational_counts(
        self, isolated_db_session: Session, mock_chronicle_repo: ChronicleRepository
    ) -> None:
        """Automated test artifacts created during testing must be isolated as HISTORICAL_TEST."""
        db = isolated_db_session

        snap = FlagsmithSnapshotRecord(
            snapshot_id="snap-prod-checkout",
            project_id=1,
            project_name="CheckoutPlatform",
            environment_id=1,
            environment_name="production",
            fingerprint="fp-test",
            completeness="COMPLETE",
            is_trusted=True,
            provenance="SYNTHETIC_FIXTURE",
            normalized_snapshot={},
            retrieved_at=datetime.now(timezone.utc),
        )
        db.add(snap)

        # Rollout created by automated browser test (UUID rollout ID)
        test_rollout = RolloutRecord(
            rollout_id="rollout-0e486c9e-7252-4c88-afab-2a8bdc88ab7e",
            feature_name="smart_cart_recovery",
            environment="production",
            experiment_id="exp-test",
            snapshot_id="snap-prod-checkout",
            status="ACTIVE",
            treatment_variants=["treatment"],
            variant_allocations=[{"variant": "control", "percentage": 90}],
            guard_policy={},
            required_metrics=["error_rate"],
        )
        db.add(test_rollout)
        db.commit()

        prov = classify_rollout_provenance(test_rollout, db)
        assert prov.provenance_classification == ProvenanceClassification.HISTORICAL_TEST.value
        assert prov.is_historical_test is True
        assert prov.is_live_provenance is False
        assert prov.is_synthetic is True

        summary = CommandCenterService.get_summary(db, mock_chronicle_repo)
        assert summary.active_rollouts_count == 0
        assert summary.historical_test_rollouts_count == 1
        assert summary.demo_rollouts_count == 0

    def test_4_unknown_provenance_never_silently_classified_as_live(
        self, isolated_db_session: Session
    ) -> None:
        """Missing snapshots or unverified telemetry must default to UNVERIFIED, never LIVE."""
        db = isolated_db_session

        # A. Rollout with no snapshot_id
        r_no_snap = RolloutRecord(
            rollout_id="rollout-missing-snapshot",
            feature_name="legacy_cache",
            environment="production",
            experiment_id="exp-no-snap",
            snapshot_id=None,
            status="ACTIVE",
            treatment_variants=["treatment"],
            variant_allocations=[],
            guard_policy={},
            required_metrics=[],
        )
        db.add(r_no_snap)

        # B. Rollout with genuine live snapshot, but zero telemetry evidence
        snap_live = FlagsmithSnapshotRecord(
            snapshot_id="snap-live-zero-telemetry",
            project_id=1,
            project_name="LiveProject",
            environment_id=1,
            environment_name="Development",
            fingerprint="fp-live",
            completeness="COMPLETE",
            is_trusted=True,
            provenance="FLAGSMITH_LIVE",
            normalized_snapshot={},
            retrieved_at=datetime.now(timezone.utc),
        )
        db.add(snap_live)

        r_live_no_telem = RolloutRecord(
            rollout_id="rollout-live-no-telemetry",
            feature_name="live_feature",
            environment="Development",
            experiment_id="exp-live",
            snapshot_id="snap-live-zero-telemetry",
            status="ACTIVE",
            treatment_variants=["treatment"],
            variant_allocations=[],
            guard_policy={},
            required_metrics=[],
            last_guard_assessment=None,
        )
        db.add(r_live_no_telem)
        db.commit()

        prov_a = classify_rollout_provenance(r_no_snap, db)
        assert prov_a.provenance_classification == ProvenanceClassification.UNVERIFIED.value
        assert prov_a.is_live_provenance is False

        prov_b = classify_rollout_provenance(r_live_no_telem, db)
        assert prov_b.provenance_classification == ProvenanceClassification.UNVERIFIED.value
        assert prov_b.is_live_provenance is False
        assert prov_b.guard_evidence_kind == EvidenceKind.MISSING.value

    def test_5_rollout_detail_and_command_center_display_consistent_provenance(
        self, isolated_db_session: Session
    ) -> None:
        """Rollout serialization and Attention Queue derive identical provenance and evidence classifications."""
        db = isolated_db_session

        snap = FlagsmithSnapshotRecord(
            snapshot_id="snap-prod-checkout",
            project_id=1,
            project_name="CheckoutPlatform",
            environment_id=1,
            environment_name="production",
            fingerprint="fp-consist",
            completeness="COMPLETE",
            is_trusted=True,
            provenance="SYNTHETIC_FIXTURE",
            normalized_snapshot={},
            retrieved_at=datetime.now(timezone.utc),
        )
        db.add(snap)

        rollout = RolloutRecord(
            rollout_id="rollout-multiple-findings",
            feature_name="recommendation_carousel",
            environment="production",
            experiment_id="exp-consist",
            snapshot_id="snap-prod-checkout",
            status="ACTIVE",
            treatment_variants=["treatment"],
            variant_allocations=[{"variant": "control", "percentage": 90}],
            guard_policy={},
            required_metrics=["error_rate"],
            last_guard_status="CRITICAL",
            last_guard_assessment={
                "overall_status": "CRITICAL",
                "sample_counts": {"control": 2000, "treatment": 2000},
            },
        )
        db.add(rollout)

        inv = InvestigationRecord(
            investigation_id="inv-consist",
            rollout_id="rollout-multiple-findings",
            finding_key="guard:http_error_rate:crit_breach",
            title="Surge",
            description="desc",
            severity="CRITICAL",
            status="OPEN",
            first_seen_at=datetime.now(timezone.utc),
            last_seen_at=datetime.now(timezone.utc),
        )
        db.add(inv)
        db.commit()

        # 1. Rollout Detail serialization
        detail = _serialize_rollout(rollout, db)

        # 2. Command Center Attention Queue item
        queue = CommandCenterService.get_attention_queue(db)
        assert len(queue) == 1
        queue_item = queue[0]

        # Assert perfect consistency
        assert detail.provenance_classification == queue_item.provenance_classification == "DEMO"
        assert detail.is_synthetic == queue_item.is_synthetic == True
        assert detail.is_historical_test == queue_item.is_historical_test == False
        assert detail.guard_evidence_kind == queue_item.evidence_kind == "SIMULATED"

    def test_6_existing_chronicle_integrity_verification(self) -> None:
        """Existing Chronicle records in rampart.db remain intact and verify without error."""
        if not os.path.exists("rampart.db"):
            pytest.skip("rampart.db not found on disk")

        # Open read-only connection to existing rampart.db to list streams
        conn = sqlite3.connect("file:rampart.db?mode=ro", uri=True)
        cursor = conn.cursor()
        cursor.execute("SELECT DISTINCT stream_key FROM chronicle_events")
        streams = [r[0] for r in cursor.fetchall()]
        conn.close()

        assert len(streams) > 0, "Expected streams in rampart.db"

        # Verify stream integrity for each stream using the real Chronicle engine
        sqlite_engine = create_engine("sqlite:///rampart.db")
        factory = sessionmaker(bind=sqlite_engine, autoflush=False, expire_on_commit=False)
        repo = ChronicleRepository(session_factory=factory)

        verifier = IntegrityVerifier(repository=repo)
        for stream in streams:
            result = verifier.verify_stream(stream)
            assert result.is_valid is True, f"Chronicle stream '{stream}' integrity failed: {result.errors}"
            assert result.event_count > 0

    def test_test_database_isolation_guard(self) -> None:
        """Automated test execution targeting persistent rampart.db must raise RuntimeError."""
        settings = Settings(
            ENVIRONMENT="test",
            OPERATING_MODE="TEST",
            DATABASE_URL="sqlite:///./rampart.db",
        )
        with pytest.raises(RuntimeError, match="Automated tests must use isolated databases"):
            create_db_engine(settings)
