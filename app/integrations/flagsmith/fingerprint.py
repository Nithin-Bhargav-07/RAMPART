"""Deterministic configuration fingerprinting for Flagsmith snapshots.

Produces a canonical SHA-256 digest over normalized evaluation and targeting configuration.
Volatile retrieval metadata (timestamps, credentials, API keys) are strictly excluded.
"""

from __future__ import annotations

import hashlib
import json
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from app.integrations.flagsmith.models import FlagsmithConfigurationSnapshot


def _serialize_condition(condition: Any) -> dict[str, Any]:
    return {
        "operator": condition.operator,
        "property": condition.property,
        "value": condition.value,
    }


def _serialize_rule(rule: Any) -> dict[str, Any]:
    conditions = sorted(
        [_serialize_condition(c) for c in rule.conditions],
        key=lambda c: (c["property"], c["operator"], str(c["value"])),
    )
    sub_rules = sorted(
        [_serialize_rule(r) for r in rule.rules],
        key=lambda r: (r["type"], json.dumps(r["conditions"], sort_keys=True)),
    )
    return {
        "type": rule.type,
        "conditions": conditions,
        "rules": sub_rules,
    }


def compute_configuration_fingerprint(
    snapshot: FlagsmithConfigurationSnapshot,
) -> str:
    """Generate a canonical SHA-256 fingerprint for a Flagsmith configuration snapshot.

    Guarantees:
    - Stable sorting: Features, states, options, segments, and rules are sorted deterministically.
    - Volatile exclusion: Omits retrieved_at, source_origin, adapter_version, API keys, credentials.
    - Deterministic JSON: Canonical encoding with UTF-8, sorted keys, no whitespace.
    """
    # 1. Sort features and their multivariate options
    sorted_features = []
    for f in sorted(snapshot.features, key=lambda x: (x.name, x.id)):
        sorted_mv_options = sorted(
            [
                {
                    "id": mvo.id,
                    "key": mvo.key,
                    "type": mvo.type,
                    "value": mvo.value,
                    "default_percentage_allocation": round(float(mvo.default_percentage_allocation), 4),
                }
                for mvo in f.multivariate_options
            ],
            key=lambda x: (x["key"] or "", x["id"]),
        )
        sorted_features.append(
            {
                "id": f.id,
                "name": f.name,
                "type": f.type,
                "default_enabled": f.default_enabled,
                "initial_value": f.initial_value,
                "multivariate_options": sorted_mv_options,
            }
        )

    # 2. Sort feature states and their multivariate allocations
    sorted_states = []
    for fs in sorted(snapshot.feature_states, key=lambda x: (x.feature_name, x.feature_segment_id or 0, x.id)):
        sorted_allocations = sorted(
            [
                {
                    "multivariate_feature_option_id": mva.multivariate_feature_option_id,
                    "percentage_allocation": round(float(mva.percentage_allocation), 4),
                    "option_key": mva.option_key,
                    "option_value": mva.option_value,
                }
                for mva in fs.multivariate_allocations
            ],
            key=lambda x: (x["option_key"] or "", x["multivariate_feature_option_id"]),
        )
        sorted_states.append(
            {
                "feature_id": fs.feature_id,
                "feature_name": fs.feature_name,
                "enabled": fs.enabled,
                "value": fs.value,
                "feature_segment_id": fs.feature_segment_id,
                "multivariate_allocations": sorted_allocations,
            }
        )

    # 3. Sort segments and rules
    sorted_segments = []
    for seg in sorted(snapshot.segments, key=lambda x: (x.name, x.id)):
        rules = sorted(
            [_serialize_rule(r) for r in seg.rules],
            key=lambda r: (r["type"], json.dumps(r["conditions"], sort_keys=True)),
        )
        sorted_segments.append(
            {
                "id": seg.id,
                "name": seg.name,
                "rules": rules,
                "feature": seg.feature,
            }
        )

    # 4. Sort feature segments (overrides)
    sorted_feature_segments = sorted(
        [
            {
                "id": fs_seg.id,
                "feature": fs_seg.feature,
                "segment": fs_seg.segment,
                "priority": fs_seg.priority,
                "segment_name": fs_seg.segment_name,
            }
            for fs_seg in snapshot.feature_segments
        ],
        key=lambda x: (x["feature"], x["priority"], x["segment"]),
    )

    canonical_representation = {
        "project": {
            "id": snapshot.project_id,
            "name": snapshot.project_name,
        },
        "environment": {
            "id": snapshot.environment_id,
            "name": snapshot.environment_name,
        },
        "features": sorted_features,
        "feature_states": sorted_states,
        "segments": sorted_segments,
        "feature_segments": sorted_feature_segments,
    }

    canonical_bytes = json.dumps(
        canonical_representation,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("utf-8")

    return hashlib.sha256(canonical_bytes).hexdigest()

