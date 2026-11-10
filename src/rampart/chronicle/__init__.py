"""RAMPART Chronicle — Evidence Store and Incident Timeline.

Preserves immutable rollout events, Gate assessments, Guard decisions,
metric observations, operator decisions, and incident lifecycles in a
structured, queryable, tamper-evident timeline.
"""

from __future__ import annotations

from rampart.chronicle.exceptions import (
    ChronicleConflictError,
    ChronicleError,
    ChronicleIntegrityError,
    ChronicleSecurityError,
    ChronicleStorageError,
    ChronicleValidationError,
)
from rampart.chronicle.hashing import (
    calculate_event_hash,
    calculate_payload_hash,
    to_canonical_json_bytes,
)
from rampart.chronicle.models import (
    ChronicleEvent,
    EventType,
    EvidenceKind,
    GateEvidenceSnapshot,
    GuardEvidenceSnapshot,
    MetricObservationSnapshot,
)
from rampart.chronicle.repository import ChronicleRepository
from rampart.chronicle.schema import ChronicleEventRecord, init_db
from rampart.chronicle.security import validate_and_sanitize_payload
from rampart.chronicle.service import ChronicleService
from rampart.chronicle.verifier import IntegrityVerifier, StreamIntegrityResult

__all__ = [
    "ChronicleConflictError",
    "ChronicleError",
    "ChronicleEvent",
    "ChronicleEventRecord",
    "ChronicleIntegrityError",
    "ChronicleRepository",
    "ChronicleSecurityError",
    "ChronicleService",
    "ChronicleStorageError",
    "ChronicleValidationError",
    "EventType",
    "EvidenceKind",
    "GateEvidenceSnapshot",
    "GuardEvidenceSnapshot",
    "IntegrityVerifier",
    "MetricObservationSnapshot",
    "StreamIntegrityResult",
    "calculate_event_hash",
    "calculate_payload_hash",
    "init_db",
    "to_canonical_json_bytes",
    "validate_and_sanitize_payload",
]

