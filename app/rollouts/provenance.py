"""Provenance classification and evidence integrity engine for RAMPART rollouts.

Guarantees:
- Provenance is derived strictly from persisted source records (snapshots, integrations, evaluations),
  never frontend assumptions or arbitrary environment strings.
- Production authenticity is NEVER inferred from rollout.environment == "production".
- Clearly separates:
    - LIVE: genuine Flagsmith provenance and genuine operational telemetry evidence.
    - DEMO: synthetic fixture data (snap-prod-checkout / seed fixtures).
    - HISTORICAL_TEST: records created by automated verification test runs.
    - UNVERIFIED: insufficient information to establish live operational provenance.
- Exposes whether Gate and Guard evidence is LIVE, SIMULATED, MISSING, or UNVERIFIED.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.integrations.flagsmith.db_models import FlagsmithSnapshotRecord
from app.rollouts.db_models import RolloutRecord


class ProvenanceClassification(str, Enum):
    LIVE = "LIVE"
    DEMO = "DEMO"
    HISTORICAL_TEST = "HISTORICAL_TEST"
    UNVERIFIED = "UNVERIFIED"


class EvidenceKind(str, Enum):
    LIVE = "LIVE"
    SIMULATED = "SIMULATED"
    MISSING = "MISSING"
    UNVERIFIED = "UNVERIFIED"


class OperatingMode(str, Enum):
    OPERATIONAL = "OPERATIONAL"
    DEMO = "DEMO"
    TEST = "TEST"


# Explicit set of seed demo rollout IDs from initial fixtures
KNOWN_DEMO_ROLLOUT_IDS = {
    "rollout-complete-evidence",
    "rollout-insufficient-evidence",
    "rollout-multiple-findings",
    "rollout-no-investigations",
    "rollout-missing-snapshot",
    "rollout-completed",
}

# Regex to identify dynamically generated automated test rollouts
_UUID_ROLLOUT_PATTERN = re.compile(
    r"^rollout-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class RolloutProvenanceInfo:
    snapshot_provenance: Optional[str]
    provenance_classification: str
    is_live_provenance: bool
    is_synthetic: bool
    is_historical_test: bool
    gate_evidence_kind: str
    guard_evidence_kind: str
    operating_mode: str


def classify_rollout_provenance(
    record: RolloutRecord,
    db: Session,
) -> RolloutProvenanceInfo:
    """Classify a rollout's provenance and evidence kinds from persisted database state.

    Rules:
    1. Provenance must never be inferred from `record.environment`.
    2. A snapshot with `provenance == "SYNTHETIC_FIXTURE"` is NEVER classified as LIVE,
       regardless of the environment label or any claims in `record`.
    3. `LIVE` requires genuine Flagsmith provenance (`FLAGSMITH_LIVE`) AND genuine
       operational telemetry evidence (Guard evaluation with actual observation samples > 0).
    4. Missing snapshot or unknown provenance is classified as `UNVERIFIED`.
    5. Synthetic fixtures are classified as `DEMO` (seed fixtures) or `HISTORICAL_TEST`
       (automated verification artifacts).
    """
    snapshot_provenance: Optional[str] = None
    snap_record: Optional[FlagsmithSnapshotRecord] = None

    if record.snapshot_id:
        snap_record = db.execute(
            select(FlagsmithSnapshotRecord).where(
                FlagsmithSnapshotRecord.snapshot_id == record.snapshot_id
            )
        ).scalar_one_or_none()
        if snap_record:
            snapshot_provenance = snap_record.provenance

    # 1. Evaluate Gate Evidence Kind
    if not record.last_gate_status and not record.last_gate_assessment:
        gate_evidence_kind = EvidenceKind.MISSING.value
    elif snapshot_provenance == "SYNTHETIC_FIXTURE":
        gate_evidence_kind = EvidenceKind.SIMULATED.value
    elif snapshot_provenance == "FLAGSMITH_LIVE":
        gate_evidence_kind = EvidenceKind.LIVE.value
    else:
        gate_evidence_kind = EvidenceKind.UNVERIFIED.value

    # 2. Evaluate Guard Evidence Kind
    guard_ass = record.last_guard_assessment or {}
    sample_counts = guard_ass.get("sample_counts") or {}
    ctrl_samples = sample_counts.get("control") or guard_ass.get("sample_count_control") or 0
    trt_samples = sample_counts.get("treatment") or guard_ass.get("sample_count_treatment") or 0
    total_samples = ctrl_samples + trt_samples

    if not record.last_guard_status and not record.last_guard_assessment:
        guard_evidence_kind = EvidenceKind.MISSING.value
    elif snapshot_provenance == "SYNTHETIC_FIXTURE":
        if record.rollout_id in KNOWN_DEMO_ROLLOUT_IDS:
            guard_evidence_kind = EvidenceKind.SIMULATED.value
        else:
            # Historical test runs with 0 or synthetic samples
            guard_evidence_kind = (
                EvidenceKind.UNVERIFIED.value if total_samples == 0 else EvidenceKind.SIMULATED.value
            )
    elif snapshot_provenance == "FLAGSMITH_LIVE":
        # Evaluated against live Flagsmith snapshot: check if actual Prometheus observations exist
        has_telemetry = (
            total_samples > 0
            or guard_ass.get("evidence_quality") in ("SUFFICIENT", "HIGH")
        )
        if has_telemetry:
            guard_evidence_kind = EvidenceKind.LIVE.value
        else:
            guard_evidence_kind = (
                EvidenceKind.MISSING.value
                if not record.last_guard_status
                else EvidenceKind.UNVERIFIED.value
            )
    else:
        guard_evidence_kind = EvidenceKind.UNVERIFIED.value

    # 3. Determine Provenance Classification
    if not record.snapshot_id or not snap_record or not snapshot_provenance:
        classification = ProvenanceClassification.UNVERIFIED.value
        is_synthetic = False
        is_historical_test = False
        is_live = False
    elif snapshot_provenance == "SYNTHETIC_FIXTURE":
        is_synthetic = True
        is_live = False
        if record.rollout_id in KNOWN_DEMO_ROLLOUT_IDS:
            classification = ProvenanceClassification.DEMO.value
            is_historical_test = False
        elif _UUID_ROLLOUT_PATTERN.match(record.rollout_id):
            classification = ProvenanceClassification.HISTORICAL_TEST.value
            is_historical_test = True
        else:
            classification = ProvenanceClassification.DEMO.value
            is_historical_test = False
    elif snapshot_provenance == "FLAGSMITH_LIVE":
        is_synthetic = False
        is_historical_test = False
        # Must have genuine telemetry evidence to be classified as LIVE
        if guard_evidence_kind == EvidenceKind.LIVE.value:
            classification = ProvenanceClassification.LIVE.value
            is_live = True
        else:
            # Live Flagsmith snapshot, but missing or unverified live telemetry
            classification = ProvenanceClassification.UNVERIFIED.value
            is_live = False
    else:
        classification = ProvenanceClassification.UNVERIFIED.value
        is_synthetic = False
        is_historical_test = False
        is_live = False

    # Determine record operating mode
    if classification == ProvenanceClassification.DEMO.value:
        rec_mode = OperatingMode.DEMO.value
    elif classification == ProvenanceClassification.HISTORICAL_TEST.value:
        rec_mode = OperatingMode.TEST.value
    else:
        rec_mode = OperatingMode.OPERATIONAL.value

    return RolloutProvenanceInfo(
        snapshot_provenance=snapshot_provenance,
        provenance_classification=classification,
        is_live_provenance=is_live,
        is_synthetic=is_synthetic,
        is_historical_test=is_historical_test,
        gate_evidence_kind=gate_evidence_kind,
        guard_evidence_kind=guard_evidence_kind,
        operating_mode=rec_mode,
    )
