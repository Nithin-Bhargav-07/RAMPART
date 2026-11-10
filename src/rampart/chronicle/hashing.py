"""Canonical serialization and SHA-256 hash chaining for RAMPART Chronicle.

Provides deterministic, reproducible hashing:
- Canonical JSON serialization (sorted keys, compact separators, normalized UTC datetimes).
- SHA-256 payload hashing.
- SHA-256 event envelope hashing.
- Cryptographic hash chaining linking events within a stream.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel


def normalize_for_canonical_json(obj: Any) -> Any:
    """Recursively normalize objects for canonical JSON serialization."""
    if isinstance(obj, BaseModel):
        return normalize_for_canonical_json(obj.model_dump(mode="json"))

    if isinstance(obj, Enum):
        return obj.value

    if isinstance(obj, datetime):
        if obj.tzinfo is None:
            obj = obj.replace(tzinfo=timezone.utc)
        else:
            obj = obj.astimezone(timezone.utc)
        return obj.isoformat()

    if isinstance(obj, dict):
        return {
            str(k): normalize_for_canonical_json(v)
            for k, v in sorted(obj.items(), key=lambda item: str(item[0]))
        }

    if isinstance(obj, (list, tuple)):
        return [normalize_for_canonical_json(item) for item in obj]

    if isinstance(obj, float):
        # Round very small floating point noise while keeping real float precision
        return round(obj, 8) if abs(obj) > 1e-12 else 0.0

    return obj


def to_canonical_json_bytes(obj: Any) -> bytes:
    """Serialize object to canonical, deterministic JSON bytes."""
    normalized = normalize_for_canonical_json(obj)
    return json.dumps(
        normalized,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")


def calculate_payload_hash(payload: Any) -> str:
    """Compute SHA-256 hex digest of a canonical payload representation."""
    raw = to_canonical_json_bytes(payload)
    return hashlib.sha256(raw).hexdigest()


def calculate_event_hash(
    event_id: str,
    stream_key: str,
    stream_sequence: int,
    event_type: str | Enum,
    schema_version: str,
    event_timestamp: datetime,
    recorded_timestamp: datetime,
    environment: str,
    feature_name: str,
    experiment_id: str | None,
    rollout_id: str | None,
    incident_id: str | None,
    correlation_id: str,
    source_component: str,
    evidence_kind: str | Enum,
    payload_hash: str,
    previous_event_hash: str | None,
) -> str:
    """Compute SHA-256 hex digest for an event envelope."""
    type_str = event_type.value if isinstance(event_type, Enum) else str(event_type)
    kind_str = evidence_kind.value if isinstance(evidence_kind, Enum) else str(evidence_kind)

    canonical_envelope = {
        "event_id": str(event_id),
        "stream_key": str(stream_key),
        "stream_sequence": int(stream_sequence),
        "event_type": type_str,
        "schema_version": str(schema_version),
        "event_timestamp": normalize_for_canonical_json(event_timestamp),
        "recorded_timestamp": normalize_for_canonical_json(recorded_timestamp),
        "environment": str(environment),
        "feature_name": str(feature_name),
        "experiment_id": str(experiment_id) if experiment_id is not None else None,
        "rollout_id": str(rollout_id) if rollout_id is not None else None,
        "incident_id": str(incident_id) if incident_id is not None else None,
        "correlation_id": str(correlation_id),
        "source_component": str(source_component),
        "evidence_kind": kind_str,
        "payload_hash": str(payload_hash),
        "previous_event_hash": str(previous_event_hash) if previous_event_hash is not None else None,
    }

    raw = to_canonical_json_bytes(canonical_envelope)
    return hashlib.sha256(raw).hexdigest()

