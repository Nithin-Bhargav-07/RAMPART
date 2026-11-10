"""Normalisation of raw Flagsmith API responses into RAMPART-owned models.

Implements:
- Standard state filtering (identity=None).
- Source-verified V2 version selection (published, live_from <= now, not soft-deleted, latest).
- Safe feature_state_value and multivariate parsing.
- Global option to environment allocation joins.
- Segment definition and feature-segment joins.
- Detection of unsupported targeting constructs.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from app.integrations.flagsmith.models import (
    FlagsmithEnvironment,
    FlagsmithFeature,
    FlagsmithFeatureSegment,
    FlagsmithFeatureState,
    FlagsmithMultivariateAllocation,
    FlagsmithMultivariateOption,
    FlagsmithProject,
    FlagsmithSegment,
    FlagsmithSegmentCondition,
    FlagsmithSegmentRule,
    FlagsmithSnapshotCompleteness,
)

logger = logging.getLogger("rampart.integrations.flagsmith.normalizer")

# Known Flagsmith segment condition operators (source-verified from flag engine)
SUPPORTED_OPERATORS = {
    "EQUAL",
    "NOT_EQUAL",
    "GREATER_THAN",
    "GREATER_THAN_INCLUSIVE",
    "LESS_THAN",
    "LESS_THAN_INCLUSIVE",
    "CONTAINS",
    "NOT_CONTAINS",
    "REGEX",
    "IN",
    "PERCENTAGE_SPLIT",
    "MODULO",
    "IS_SET",
    "IS_NOT_SET",
}


def parse_iso_datetime(dt_str: Optional[str]) -> Optional[datetime]:
    """Safely parse ISO datetime string with UTC timezone awareness."""
    if not dt_str:
        return None
    try:
        dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except (ValueError, TypeError):
        return None


def is_state_soft_deleted(state: dict[str, Any]) -> bool:
    """Check if a feature state or its underlying version is soft-deleted."""
    if state.get("deleted_at") is not None:
        return True
    if state.get("version_deleted_at") is not None:
        return True
    efv = state.get("environment_feature_version")
    if isinstance(efv, dict) and efv.get("deleted_at") is not None:
        return True
    return False


def is_v2_state_published(state: dict[str, Any]) -> bool:
    """Verify that a V2 feature state version is published (published_at is not null).

    Flagsmith V2 version selection condition: published_at IS NOT NULL.
    Unpublished drafts have published_at=None or published=False.
    """
    # 1. Direct boolean flag if present
    if state.get("published") is False:
        return False

    # 2. Check top-level published_at
    if "published_at" in state and state.get("published_at") is None:
        return False

    # 3. Check version_published_at
    if "version_published_at" in state and state.get("version_published_at") is None:
        return False

    # 4. Check nested environment_feature_version object
    efv = state.get("environment_feature_version")
    if isinstance(efv, dict):
        if efv.get("published") is False:
            return False
        if "published_at" in efv and efv.get("published_at") is None:
            return False
        if efv.get("deleted_at") is not None:
            return False

    return True


def get_state_effective_live_from(state: dict[str, Any]) -> Optional[datetime]:
    """Retrieve effective live_from timestamp from state or nested version."""
    live_from_str = state.get("live_from")
    if not live_from_str:
        efv = state.get("environment_feature_version")
        if isinstance(efv, dict):
            live_from_str = efv.get("live_from")
    return parse_iso_datetime(live_from_str)


def extract_feature_state_value(raw_val: Any) -> Any:
    """Safely extract primitive value from raw feature state value field or object."""
    if isinstance(raw_val, dict):
        val_type = raw_val.get("type")
        if val_type == "unicode":
            return raw_val.get("string_value")
        elif val_type == "int":
            return raw_val.get("integer_value")
        elif val_type == "bool":
            return raw_val.get("boolean_value")
        elif "value" in raw_val:
            return raw_val.get("value")
    return raw_val


def extract_option_value(raw_opt: dict[str, Any]) -> Any:
    """Extract value from raw multivariate option dictionary."""
    opt_type = raw_opt.get("type")
    if opt_type == "unicode" or opt_type == "str":
        return raw_opt.get("string_value")
    elif opt_type == "int":
        return raw_opt.get("integer_value")
    elif opt_type == "bool":
        return raw_opt.get("boolean_value")
    # Fallback to direct value if present
    if "value" in raw_opt:
        return raw_opt["value"]
    # Check whichever string/int/bool is non-null
    for k in ("string_value", "integer_value", "boolean_value"):
        if raw_opt.get(k) is not None:
            return raw_opt[k]
    return None


class FlagsmithNormalizer:
    """Normalizes raw Flagsmith API responses into RAMPART-owned typed models."""

    def __init__(self) -> None:
        self.issues: List[str] = []

    def _record_issue(self, message: str) -> None:
        logger.warning(message)
        self.issues.append(message)

    def normalize_project(self, raw_project: dict[str, Any]) -> FlagsmithProject:
        return FlagsmithProject(
            id=int(raw_project["id"]),
            name=str(raw_project["name"]),
            uuid=raw_project.get("uuid"),
            organisation=raw_project.get("organisation"),
            hide_disabled_flags=bool(raw_project.get("hide_disabled_flags", False)),
        )

    def normalize_environment(self, raw_env: dict[str, Any]) -> FlagsmithEnvironment:
        return FlagsmithEnvironment(
            id=int(raw_env["id"]),
            name=str(raw_env["name"]),
            project=int(raw_env["project"]),
            use_v2_feature_versioning=bool(raw_env.get("use_v2_feature_versioning", False)),
            allow_client_traits=bool(raw_env.get("allow_client_traits", True)),
        )

    def normalize_multivariate_options(
        self,
        raw_options: List[dict[str, Any]],
        feature_id: int,
    ) -> List[FlagsmithMultivariateOption]:
        options: List[FlagsmithMultivariateOption] = []
        for raw in raw_options:
            try:
                opt = FlagsmithMultivariateOption(
                    id=int(raw["id"]),
                    feature=int(raw.get("feature", feature_id)),
                    type=str(raw.get("type", "unicode")),
                    value=extract_option_value(raw),
                    key=raw.get("key"),
                    default_percentage_allocation=float(raw.get("default_percentage_allocation", 0.0) or 0.0),
                )
                options.append(opt)
            except Exception as exc:
                self._record_issue(f"Malformed multivariate option for feature {feature_id}: {exc}")
        return options

    def normalize_features(
        self,
        raw_features: List[dict[str, Any]],
        mv_options_by_feature: Dict[int, List[FlagsmithMultivariateOption]],
    ) -> List[FlagsmithFeature]:
        features: List[FlagsmithFeature] = []
        for raw in raw_features:
            feat_id = int(raw["id"])
            feat_type = str(raw.get("type", "FLAG")).upper()
            mv_options = mv_options_by_feature.get(feat_id, [])

            feature = FlagsmithFeature(
                id=feat_id,
                name=str(raw["name"]),
                type=feat_type,
                default_enabled=bool(raw.get("default_enabled", False)),
                initial_value=raw.get("initial_value"),
                description=raw.get("description"),
                project=int(raw["project"]),
                multivariate_options=mv_options,
            )
            features.append(feature)
        return features

    def normalize_segment_condition(
        self, raw_cond: dict[str, Any], segment_name: str
    ) -> FlagsmithSegmentCondition:
        operator = str(raw_cond.get("operator", "")).upper()
        if operator not in SUPPORTED_OPERATORS:
            self._record_issue(
                f"Unsupported segment operator '{operator}' in segment '{segment_name}'"
            )

        return FlagsmithSegmentCondition(
            operator=operator,
            property=str(raw_cond.get("property", "")),
            value=raw_cond.get("value"),
        )

    def normalize_segment_rule(
        self, raw_rule: dict[str, Any], segment_name: str
    ) -> FlagsmithSegmentRule:
        rule_type = str(raw_rule.get("type", "ALL")).upper()
        conditions = [
            self.normalize_segment_condition(c, segment_name)
            for c in raw_rule.get("conditions", [])
        ]
        sub_rules = [
            self.normalize_segment_rule(r, segment_name)
            for r in raw_rule.get("rules", [])
        ]
        return FlagsmithSegmentRule(
            type=rule_type,
            rules=sub_rules,
            conditions=conditions,
        )

    def normalize_segments(self, raw_segments: List[dict[str, Any]]) -> List[FlagsmithSegment]:
        segments: List[FlagsmithSegment] = []
        for raw in raw_segments:
            seg_id = int(raw["id"])
            seg_name = str(raw.get("name", f"segment_{seg_id}"))
            rules = [
                self.normalize_segment_rule(r, seg_name)
                for r in raw.get("rules", [])
            ]
            segments.append(
                FlagsmithSegment(
                    id=seg_id,
                    name=seg_name,
                    description=raw.get("description"),
                    project=int(raw["project"]),
                    rules=rules,
                    feature=raw.get("feature"),
                )
            )
        return segments

    def normalize_feature_segments(
        self,
        raw_feature_segments: List[dict[str, Any]],
        segments_by_id: Dict[int, FlagsmithSegment],
    ) -> List[FlagsmithFeatureSegment]:
        mappings: List[FlagsmithFeatureSegment] = []
        for raw in raw_feature_segments:
            seg_id = int(raw["segment"])
            seg_name = segments_by_id.get(seg_id).name if seg_id in segments_by_id else None
            if seg_name is None:
                self._record_issue(
                    f"FeatureSegment {raw.get('id')} references unknown segment ID {seg_id}"
                )

            mappings.append(
                FlagsmithFeatureSegment(
                    id=int(raw["id"]),
                    feature=int(raw["feature"]),
                    segment=seg_id,
                    environment=int(raw["environment"]),
                    priority=int(raw.get("priority", 0)),
                    segment_name=seg_name,
                )
            )
        return mappings

    def filter_and_select_latest_feature_states(
        self,
        raw_states: List[dict[str, Any]],
        use_v2_versioning: bool,
        features_by_id: Dict[int, FlagsmithFeature],
    ) -> List[dict[str, Any]]:
        """Filter out overrides and select latest valid state per feature.

        Guarantees:
        - Excludes identity-specific overrides (identity must be None).
        - Excludes segment-specific overrides (feature_segment must be None; segment overrides
          are retrieved and mapped separately via feature_segments).
        - Excludes soft-deleted states and versions.
        - In V2 environments:
            1. published_at is not null (excludes unpublished draft versions).
            2. live_from <= current UTC time (excludes future scheduled versions).
            3. Latest applicable live_from selected among published versions.
            4. Exclusion of soft-deleted versions.
        """
        now = datetime.now(timezone.utc)

        # 1. Filter candidates
        valid_candidates: List[dict[str, Any]] = []
        for state in raw_states:
            # Exclude identity-specific overrides
            if state.get("identity") is not None:
                continue

            # Exclude segment-specific overrides (these are tracked separately via feature_segments)
            if state.get("feature_segment") is not None:
                continue

            # Exclude soft-deleted states or versions
            if is_state_soft_deleted(state):
                continue

            # In V2 versioning: must be published
            if use_v2_versioning and not is_v2_state_published(state):
                continue

            # Check effective live_from <= now
            live_from_dt = get_state_effective_live_from(state)
            if live_from_dt and live_from_dt > now:
                continue  # Scheduled in future, not live yet

            valid_candidates.append(state)

        # 2. Group candidates by feature_id
        grouped: Dict[int, List[dict[str, Any]]] = {}
        for state in valid_candidates:
            f_val = state.get("feature")
            feat_id = f_val.get("id") if isinstance(f_val, dict) else f_val
            if feat_id is None:
                continue
            grouped.setdefault(int(feat_id), []).append(state)

        # 3. For each feature, select the authoritative latest state
        selected: List[dict[str, Any]] = []
        for feat_id, states in grouped.items():
            if len(states) == 1:
                selected.append(states[0])
                continue

            # Multiple states for same feature: apply version selection
            if use_v2_versioning:
                # V2: order by latest effective live_from desc, then id desc
                def v2_sort_key(s: dict[str, Any]) -> Tuple[datetime, int]:
                    dt = get_state_effective_live_from(s) or datetime.min.replace(tzinfo=timezone.utc)
                    return (dt, int(s.get("id", 0)))

                states.sort(key=v2_sort_key, reverse=True)
                selected.append(states[0])
            else:
                # V1: order by version desc, then live_from desc, then id desc
                def v1_sort_key(s: dict[str, Any]) -> Tuple[int, datetime, int]:
                    v = int(s.get("version") or 0)
                    dt = get_state_effective_live_from(s) or datetime.min.replace(tzinfo=timezone.utc)
                    return (v, dt, int(s.get("id", 0)))

                states.sort(key=v1_sort_key, reverse=True)
                selected.append(states[0])

        return selected

    def normalize_feature_states(
        self,
        raw_states: List[dict[str, Any]],
        use_v2_versioning: bool,
        features_by_id: Dict[int, FlagsmithFeature],
    ) -> List[FlagsmithFeatureState]:
        selected_raw_states = self.filter_and_select_latest_feature_states(
            raw_states,
            use_v2_versioning,
            features_by_id,
        )

        feature_states: List[FlagsmithFeatureState] = []
        for raw in selected_raw_states:
            f_val = raw.get("feature")
            feat_id = int(f_val.get("id") if isinstance(f_val, dict) else f_val)
            feature = features_by_id.get(feat_id)

            feat_name = feature.name if feature else raw.get("feature_name", f"feature_{feat_id}")
            if feature is None:
                self._record_issue(f"FeatureState {raw.get('id')} references unknown feature ID {feat_id}")

            # Multivariate allocations
            raw_allocs = raw.get("multivariate_feature_state_values", [])
            allocations: List[FlagsmithMultivariateAllocation] = []
            total_percentage = 0.0

            mv_options_map = (
                {opt.id: opt for opt in feature.multivariate_options}
                if feature
                else {}
            )

            for raw_alloc in raw_allocs:
                opt_id_val = raw_alloc.get("multivariate_feature_option")
                opt_id = int(opt_id_val.get("id") if isinstance(opt_id_val, dict) else opt_id_val)
                pct = float(raw_alloc.get("percentage_allocation", 0.0))
                total_percentage += pct

                matched_opt = mv_options_map.get(opt_id)
                if not matched_opt:
                    self._record_issue(
                        f"Multivariate allocation references unknown option ID {opt_id} for feature '{feat_name}'"
                    )

                allocations.append(
                    FlagsmithMultivariateAllocation(
                        multivariate_feature_option_id=opt_id,
                        percentage_allocation=pct,
                        option_value=matched_opt.value if matched_opt else None,
                        option_key=matched_opt.key if matched_opt else None,
                    )
                )

            if total_percentage > 100.0001:
                self._record_issue(
                    f"Multivariate percentage allocations exceed 100% ({total_percentage}%) for feature '{feat_name}'"
                )

            seg_id_val = raw.get("feature_segment")
            seg_id = (
                int(seg_id_val.get("id") if isinstance(seg_id_val, dict) else seg_id_val)
                if seg_id_val is not None
                else None
            )

            efv_val = raw.get("environment_feature_version")
            version_uuid = str(efv_val) if efv_val else None

            fs = FlagsmithFeatureState(
                id=int(raw["id"]),
                feature_id=feat_id,
                feature_name=feat_name,
                enabled=bool(raw.get("enabled", False)),
                value=extract_feature_state_value(raw.get("feature_state_value")),
                environment_id=int(raw["environment"]),
                version=int(raw["version"]) if raw.get("version") is not None else None,
                version_uuid=version_uuid,
                live_from=parse_iso_datetime(raw.get("live_from")),
                feature_segment_id=seg_id,
                multivariate_allocations=allocations,
            )
            feature_states.append(fs)

        return feature_states

    def determine_completeness(self) -> FlagsmithSnapshotCompleteness:
        """Evaluate recorded issues to determine snapshot completeness."""
        if not self.issues:
            return FlagsmithSnapshotCompleteness.COMPLETE

        # Check if any issue indicates unsupported constructs
        for issue in self.issues:
            if "unsupported" in issue.lower() or "exceed 100%" in issue.lower():
                return FlagsmithSnapshotCompleteness.UNSUPPORTED

        return FlagsmithSnapshotCompleteness.PARTIAL

