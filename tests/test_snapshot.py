"""Tests for EvaluationSnapshot and classify_flag().

All tests use real flagsmith==6.5.0 SDK model objects (Flag, DefaultFlag,
ExperimentMetadata, Flags) to verify behaviour against the pinned dependency,
not against mocks of SDK internals.

Coverage
--------
SDK contract verification
  - Flag field shape matches the RAMPART-required interface
  - DefaultFlag has no variant or experiment attributes
  - Flags.get_flag() raises on missing feature without a default handler
  - Flags.get_flag() returns the flag at the given key
  - Flags.get_flag() returns a DefaultFlag when a default_flag_handler is set

classify_flag: DefaultFlag
  - state=DEFAULT, label="default", is_default=True
  - experiment_id="none"
  - enabled reflects the DefaultFlag's enabled value
  - feature_name preserved

classify_flag: Disabled flag
  - state=DISABLED, label="disabled"
  - is_default=False, enabled=False
  - Disabled flag with variant set must NOT be classified as ASSIGNED
  - experiment_id preserved even on disabled flags
  - No experiment → experiment_id="none"

classify_flag: Assigned variant
  - state=ASSIGNED for non-None variant in allowed_variants
  - Valid treatment key preserved as label
  - "control" key valid when in allowed_variants
  - SDK-returned variant NOT in allowed_variants → "unrecognised"
  - Adversarial / injection attempt blocked
  - enabled=True, is_default=False
  - experiment_id extracted correctly
  - No experiment → experiment_id="none"

classify_flag: Not reported (enabled, variant=None)
  - state=NOT_REPORTED, label="not_reported"
  - NEVER relabelled as "control"
  - enabled=True, is_default=False

Snapshot properties
  - Frozen (immutable)
  - No PII fields
  - Equality by value
  - Hashable
  - evaluation_source="remote" for all states
"""

from __future__ import annotations

import dataclasses

import pytest
from flagsmith.exceptions import FlagsmithFeatureDoesNotExistError
from flagsmith.models import DefaultFlag, Flags

from rampart.snapshot import (
    EVALUATION_SOURCE_REMOTE,
    VariantState,
    classify_flag,
)
from tests.helpers import (
    ALLOWED_VARIANTS,
    FEATURE_NAME,
    make_default_flag,
    make_experiment,
    make_flag,
)


# ── SDK contract verification ─────────────────────────────────────────────────

class TestV650SDKContract:
    """Verify the flagsmith==6.5.0 SDK model shape RAMPART depends on.

    These tests confirm SDK behaviour as documented in
    research/rampart_sdk_version_verification.md before testing RAMPART
    classification logic on top of it.
    """

    def test_flag_has_all_required_fields(self) -> None:
        """Flag dataclass must expose every field RAMPART depends on."""
        exp = make_experiment(id=42)
        flag = make_flag(
            enabled=True,
            variant="treatment_a",
            value="blue-config",
            feature_id=7,
            feature_name="checkout",
            reason="FEATURE_SEGMENT_MATCH",
            experiment=exp,
        )
        assert flag.enabled is True
        assert flag.value == "blue-config"
        assert flag.feature_id == 7
        assert flag.feature_name == "checkout"
        assert flag.variant == "treatment_a"
        assert flag.reason == "FEATURE_SEGMENT_MATCH"
        assert flag.experiment is not None
        assert flag.experiment.id == 42
        assert flag.is_default is False

    def test_default_flag_has_no_variant_attribute(self) -> None:
        """DefaultFlag must not define 'variant' — RAMPART guards this path."""
        default = make_default_flag(enabled=False, value=None)
        assert default.is_default is True
        assert not hasattr(default, "variant"), (
            "DefaultFlag must not define 'variant' in flagsmith==6.5.0"
        )
        assert not hasattr(default, "experiment"), (
            "DefaultFlag must not define 'experiment' in flagsmith==6.5.0"
        )

    def test_missing_flag_no_handler_raises(self) -> None:
        """get_flag() must raise FlagsmithFeatureDoesNotExistError for absent features."""
        flags = Flags(flags={})
        with pytest.raises(FlagsmithFeatureDoesNotExistError):
            flags.get_flag("absent_feature")

    def test_flags_get_flag_returns_configured_flag(self) -> None:
        """Flags.get_flag() must return the Flag stored at the given key."""
        flag = make_flag(enabled=True, variant="treatment_a")
        flags = Flags(flags={FEATURE_NAME: flag})
        result = flags.get_flag(FEATURE_NAME)
        assert result is flag

    def test_default_flag_handler_returns_default_flag(self) -> None:
        """When default_flag_handler is set, get_flag() returns DefaultFlag for absent feature."""
        handler = lambda name: DefaultFlag(enabled=False, value=None)
        flags = Flags(flags={}, default_flag_handler=handler)
        result = flags.get_flag("absent_feature")
        assert isinstance(result, DefaultFlag)
        assert result.is_default is True


# ── classify_flag: DefaultFlag ────────────────────────────────────────────────

class TestClassifyDefaultFlag:
    def test_state_is_default(self) -> None:
        flag = make_default_flag()
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.state is VariantState.DEFAULT

    def test_variant_label_is_default(self) -> None:
        flag = make_default_flag()
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.variant_label == "default"

    def test_is_default_true(self) -> None:
        flag = make_default_flag()
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.is_default is True

    def test_experiment_id_is_none_string(self) -> None:
        """DefaultFlag has no experiment metadata; experiment_id must be 'none'."""
        flag = make_default_flag()
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.experiment_id == "none"

    def test_enabled_false_by_default(self) -> None:
        flag = make_default_flag(enabled=False)
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.enabled is False

    def test_enabled_true_when_handler_enables(self) -> None:
        """DefaultFlag enabled=True must be preserved."""
        flag = make_default_flag(enabled=True, value="fallback")
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.enabled is True

    def test_feature_name_preserved(self) -> None:
        flag = make_default_flag()
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.feature_name == FEATURE_NAME

    def test_evaluation_source_is_remote(self) -> None:
        flag = make_default_flag()
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.evaluation_source == EVALUATION_SOURCE_REMOTE


# ── classify_flag: Disabled flag ──────────────────────────────────────────────

class TestClassifyDisabledFlag:
    def test_state_is_disabled(self) -> None:
        flag = make_flag(enabled=False)
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.state is VariantState.DISABLED

    def test_variant_label_is_disabled(self) -> None:
        flag = make_flag(enabled=False)
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.variant_label == "disabled"

    def test_is_default_false(self) -> None:
        flag = make_flag(enabled=False)
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.is_default is False

    def test_enabled_false(self) -> None:
        flag = make_flag(enabled=False)
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.enabled is False

    def test_disabled_with_variant_not_classified_as_assigned(self) -> None:
        """A disabled Flag with variant set must still be classified as DISABLED."""
        flag = make_flag(enabled=False, variant="treatment_a")
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.state is VariantState.DISABLED
        assert snap.variant_label == "disabled"

    def test_experiment_id_preserved_on_disabled_flag(self) -> None:
        """Disabled flags may carry experiment metadata; it is preserved."""
        exp = make_experiment(id=99)
        flag = make_flag(enabled=False, experiment=exp)
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.experiment_id == "99"

    def test_no_experiment_gives_none_string(self) -> None:
        flag = make_flag(enabled=False, experiment=None)
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.experiment_id == "none"

    def test_evaluation_source_is_remote(self) -> None:
        flag = make_flag(enabled=False)
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.evaluation_source == EVALUATION_SOURCE_REMOTE


# ── classify_flag: Assigned variant ───────────────────────────────────────────

class TestClassifyAssignedVariant:
    def test_state_is_assigned(self) -> None:
        flag = make_flag(enabled=True, variant="treatment_a")
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.state is VariantState.ASSIGNED

    def test_valid_treatment_a_preserved(self) -> None:
        flag = make_flag(enabled=True, variant="treatment_a")
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.variant_label == "treatment_a"

    def test_valid_treatment_b_preserved(self) -> None:
        flag = make_flag(enabled=True, variant="treatment_b")
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.variant_label == "treatment_b"

    def test_control_key_valid_when_in_allowlist(self) -> None:
        """'control' is a valid variant key when explicitly listed in allowed_variants."""
        flag = make_flag(enabled=True, variant="control")
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.state is VariantState.ASSIGNED
        assert snap.variant_label == "control"

    def test_unrecognised_variant_blocked(self) -> None:
        """SDK-returned variant not in allowed_variants must become 'unrecognised'."""
        flag = make_flag(enabled=True, variant="secret_internal_flag_z")
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.state is VariantState.ASSIGNED
        assert snap.variant_label == "unrecognised"

    def test_adversarial_variant_key_blocked(self) -> None:
        """Prometheus label-injection attempt via variant key must be blocked."""
        flag = make_flag(
            enabled=True,
            variant='treatment{env="prod",__name__="injected_metric"}',
        )
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.variant_label == "unrecognised"

    def test_empty_string_variant_blocked(self) -> None:
        """An empty-string variant is not in allowed_variants and must be blocked."""
        flag = make_flag(enabled=True, variant="")
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        # An empty string variant IS not None, so state is ASSIGNED, but label is unrecognised
        # because "" is not in ALLOWED_VARIANTS.
        assert snap.state is VariantState.ASSIGNED
        assert snap.variant_label == "unrecognised"

    def test_enabled_true(self) -> None:
        flag = make_flag(enabled=True, variant="treatment_a")
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.enabled is True

    def test_is_default_false(self) -> None:
        flag = make_flag(enabled=True, variant="treatment_a")
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.is_default is False

    def test_experiment_id_extracted(self) -> None:
        exp = make_experiment(id=42)
        flag = make_flag(enabled=True, variant="treatment_a", experiment=exp)
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.experiment_id == "42"

    def test_no_experiment_gives_none_string(self) -> None:
        flag = make_flag(enabled=True, variant="treatment_a", experiment=None)
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.experiment_id == "none"

    def test_evaluation_source_is_remote(self) -> None:
        flag = make_flag(enabled=True, variant="treatment_a")
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.evaluation_source == EVALUATION_SOURCE_REMOTE


# ── classify_flag: Not reported ───────────────────────────────────────────────

class TestClassifyNotReported:
    def test_state_is_not_reported(self) -> None:
        flag = make_flag(enabled=True, variant=None)
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.state is VariantState.NOT_REPORTED

    def test_variant_label_is_not_reported(self) -> None:
        flag = make_flag(enabled=True, variant=None)
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.variant_label == "not_reported"

    def test_never_relabelled_as_control(self) -> None:
        """variant=None MUST NOT produce 'control' — SDK does not map None to control."""
        flag = make_flag(enabled=True, variant=None)
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.variant_label != "control", (
            "variant=None must not be relabelled as 'control'. "
            "The SDK does not assign a control key for None variant."
        )

    def test_enabled_true(self) -> None:
        flag = make_flag(enabled=True, variant=None)
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.enabled is True

    def test_is_default_false(self) -> None:
        flag = make_flag(enabled=True, variant=None)
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.is_default is False

    def test_experiment_id_preserved(self) -> None:
        """Non-multivariate flag with experiment metadata: ID is preserved."""
        exp = make_experiment(id=7)
        flag = make_flag(enabled=True, variant=None, experiment=exp)
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.experiment_id == "7"

    def test_evaluation_source_is_remote(self) -> None:
        flag = make_flag(enabled=True, variant=None)
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap.evaluation_source == EVALUATION_SOURCE_REMOTE


# ── Snapshot properties ───────────────────────────────────────────────────────

class TestSnapshotProperties:
    def test_snapshot_is_frozen(self) -> None:
        """EvaluationSnapshot must be immutable (frozen dataclass)."""
        flag = make_flag(enabled=True, variant="treatment_a")
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        with pytest.raises((AttributeError, TypeError)):
            snap.variant_label = "tampered"  # type: ignore[misc]

    def test_snapshot_contains_no_pii_fields(self) -> None:
        """EvaluationSnapshot must not define any identity, traits, or PII fields."""
        flag = make_flag(enabled=True, variant="treatment_a")
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        field_names = {f.name for f in dataclasses.fields(snap)}
        pii_field_names = {
            "identity", "user_id", "identifier", "traits",
            "email", "phone", "name", "ip_address",
        }
        overlap = field_names & pii_field_names
        assert not overlap, f"Snapshot must not contain PII fields: {overlap}"

    def test_snapshot_equality_by_value(self) -> None:
        """Two snapshots produced from the same flag must be equal."""
        flag = make_flag(enabled=True, variant="treatment_a")
        snap_a = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        snap_b = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap_a == snap_b

    def test_snapshots_with_different_variants_not_equal(self) -> None:
        flag_a = make_flag(enabled=True, variant="treatment_a")
        flag_b = make_flag(enabled=True, variant="treatment_b")
        snap_a = classify_flag(flag_a, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        snap_b = classify_flag(flag_b, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        assert snap_a != snap_b

    def test_snapshot_is_hashable(self) -> None:
        """Frozen dataclass must be hashable for use in sets and dict keys."""
        flag = make_flag(enabled=True, variant="treatment_a")
        snap = classify_flag(flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS)
        s = {snap}  # Must not raise TypeError.
        assert snap in s

    def test_evaluation_source_remote_for_all_states(self) -> None:
        """MVP: evaluation_source must be 'remote' for every classification path."""
        cases = [
            make_flag(enabled=True, variant="treatment_a"),
            make_flag(enabled=True, variant=None),
            make_flag(enabled=False),
            make_default_flag(),
        ]
        for flag in cases:
            snap = classify_flag(
                flag, feature_name=FEATURE_NAME, allowed_variants=ALLOWED_VARIANTS
            )
            assert snap.evaluation_source == EVALUATION_SOURCE_REMOTE, (
                f"Expected 'remote', got {snap.evaluation_source!r} for state {snap.state}"
            )

