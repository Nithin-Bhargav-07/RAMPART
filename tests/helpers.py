"""Shared test helpers and constants for RAMPART tests.

Uses real flagsmith==6.5.0 SDK model objects (Flag, DefaultFlag,
ExperimentMetadata) to construct test fixtures verified against the pinned
dependency. No mocks of SDK internals are used in helper-level construction.
"""

from __future__ import annotations

from flagsmith.models import DefaultFlag, ExperimentMetadata, Flag

# ── Constants ─────────────────────────────────────────────────────────────────

# Feature key used throughout tests. Drawn from an imaginary allowlist.
FEATURE_NAME: str = "checkout_redesign"

# Identity used for SDK calls in wrapper tests only; must never appear in
# snapshot field values.
IDENTITY: str = "test-identity-rampart-001"

# Valid variant vocabulary for the imaginary checkout_redesign experiment.
ALLOWED_VARIANTS: frozenset[str] = frozenset({"control", "treatment_a", "treatment_b"})


# ── Flag model factories ──────────────────────────────────────────────────────

def make_flag(
    *,
    enabled: bool,
    variant: str | None = None,
    value: str | int | float | bool | None = "config-value",
    feature_name: str = FEATURE_NAME,
    feature_id: int = 1,
    experiment: ExperimentMetadata | None = None,
    reason: str | None = None,
) -> Flag:
    """Construct a real flagsmith.models.Flag for use in tests.

    All fields match the verified flagsmith==6.5.0 Flag dataclass signature
    (models.py L109-L130).
    """
    return Flag(
        enabled=enabled,
        value=value,
        feature_id=feature_id,
        feature_name=feature_name,
        variant=variant,
        reason=reason,
        experiment=experiment,
    )


def make_default_flag(
    *,
    enabled: bool = False,
    value: str | int | float | bool | None = None,
) -> DefaultFlag:
    """Construct a real flagsmith.models.DefaultFlag for use in tests.

    DefaultFlag only exposes ``enabled``, ``value``, and ``is_default=True``
    (verified: flagsmith==6.5.0 models.py L104-L112).
    """
    return DefaultFlag(enabled=enabled, value=value)


def make_experiment(
    *,
    id: int = 42,
    name: str = "checkout_redesign_experiment",
    in_experiment: bool = True,
) -> ExperimentMetadata:
    """Construct a real flagsmith.models.ExperimentMetadata for use in tests.

    Fields match the verified flagsmith==6.5.0 ExperimentMetadata dataclass
    (models.py L76-L103).
    """
    return ExperimentMetadata(id=id, name=name, in_experiment=in_experiment)

