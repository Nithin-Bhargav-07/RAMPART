"""EvaluationSnapshot — immutable record of a Flagsmith flag evaluation result.

Verified against flagsmith==6.5.0, commit b995df487f6e1355794add6767ea79a024c3437b.
See research/rampart_sdk_version_verification.md for the full SDK contract.

Design decisions
----------------
- Uses ``flag.is_default`` as the primary discriminator between ``Flag`` and
  ``DefaultFlag``. This is the designed signal in the SDK and is robust to
  minor packaging changes.
- ``DefaultFlag`` does NOT define ``variant`` or ``experiment`` attributes
  (verified in flagsmith==6.5.0 models.py L104-L112). Every attribute access
  on a DefaultFlag result is guarded via ``getattr(..., default)``.
- ``variant=None`` on a real ``Flag`` is classified as NOT_REPORTED, never as
  "control". The SDK does not convert ``None`` to a control key (confirmed in
  the verification report).
- Variant labels are validated against an explicit ``allowed_variants`` set.
  An SDK-returned variant not in that set is recorded as ``"unrecognised"``
  to prevent arbitrary strings from reaching Prometheus label cardinality.
- No identity, traits, or PII are stored in the snapshot.
"""

from __future__ import annotations

import enum
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    # Import only for type hints; not needed at runtime in this module.
    from flagsmith.models import DefaultFlag, Flag  # noqa: F401

# Evaluation source identifier for the MVP (remote only; local eval deferred).
EVALUATION_SOURCE_REMOTE: str = "remote"

# Labels that are reserved by the classification logic.
# They must never appear in an experiment's allowed_variants frozenset.
_RESERVED_LABELS: frozenset[str] = frozenset(
    {"default", "disabled", "not_reported", "unrecognised"}
)


class VariantState(str, enum.Enum):
    """Four-state classification of a Flagsmith flag evaluation result.

    Exactly one state applies per evaluation:

    DEFAULT
        The SDK returned a ``DefaultFlag`` (feature absent, default handler
        used, or ``is_default=True``). No variant or experiment metadata is
        available. Must not be treated as a treatment or control assignment.

    DISABLED
        The SDK returned a real ``Flag`` with ``enabled=False``. The feature
        exists in Flagsmith but is turned off for this identity/environment.
        Even if ``variant`` or experiment metadata is set on the flag, it is
        NOT used as a treatment assignment in this state.

    ASSIGNED
        The SDK returned a real ``Flag`` with ``enabled=True`` and a
        non-``None`` ``variant`` key that appears in ``allowed_variants``.
        ``variant_label`` carries the validated variant key.

    NOT_REPORTED
        The SDK returned a real ``Flag`` with ``enabled=True`` and
        ``variant=None``. Occurs for non-multivariate flags. Must never be
        relabelled as ``"control"`` without an explicit product-level mapping.
    """

    DEFAULT = "default"
    DISABLED = "disabled"
    ASSIGNED = "assigned"
    NOT_REPORTED = "not_reported"


@dataclass(frozen=True)
class EvaluationSnapshot:
    """Immutable record of a single Flagsmith flag evaluation.

    Captured at evaluation time from the official Flagsmith Python SDK v6.5.0.
    Contains no identity, traits, or PII. The ``variant_label`` field is
    bounded to the configured ``allowed_variants`` set and is safe for use as
    a Prometheus label.

    Attributes
    ----------
    feature_name:
        The Flagsmith feature key that was evaluated. Drawn from the
        caller-controlled allowlist, never from raw SDK response strings.
    state:
        Four-state classification of the evaluation result.
    variant_label:
        A bounded label safe for Prometheus metric dimensions. For
        ``ASSIGNED``, a validated key from ``allowed_variants`` or the
        string ``"unrecognised"`` if the SDK returned an unexpected key.
        For all other states, the state's own string value.
    enabled:
        Whether the flag was enabled at evaluation time.
    experiment_id:
        ``str(flag.experiment.id)`` when experiment metadata is present,
        otherwise ``"none"``. Always ``"none"`` for ``DefaultFlag`` results
        and when environment-only evaluation is used.
    is_default:
        ``True`` when the SDK returned a ``DefaultFlag`` (not a real ``Flag``).
    evaluation_source:
        ``"remote"`` for all MVP evaluations (local eval deferred).
    """

    feature_name: str
    state: VariantState
    variant_label: str
    enabled: bool
    experiment_id: str
    is_default: bool
    evaluation_source: str


def classify_flag(
    flag: Flag | DefaultFlag,
    *,
    feature_name: str,
    allowed_variants: frozenset[str],
    evaluation_source: str = EVALUATION_SOURCE_REMOTE,
) -> EvaluationSnapshot:
    """Build an ``EvaluationSnapshot`` from a Flagsmith SDK flag result.

    Verified against flagsmith==6.5.0 ``Flag`` and ``DefaultFlag`` model
    shapes. See research/rampart_sdk_version_verification.md §Verified API
    and model behaviour.

    Parameters
    ----------
    flag:
        Result of ``Flags.get_flag(feature_name)``. Must be a ``Flag`` or
        ``DefaultFlag`` from ``flagsmith.models``.
    feature_name:
        The Flagsmith feature key that was evaluated.
    allowed_variants:
        Frozenset of valid variant keys for this experiment. Any SDK-returned
        variant not in this set is recorded as ``"unrecognised"`` to prevent
        arbitrary strings from becoming Prometheus label values.
        Must not contain the reserved labels: ``default``, ``disabled``,
        ``not_reported``, or ``unrecognised``.
    evaluation_source:
        ``"remote"`` for all MVP evaluations.

    Returns
    -------
    EvaluationSnapshot
        Immutable snapshot of the evaluation result.

    Notes on DefaultFlag handling
    ------------------------------
    ``DefaultFlag`` does not have ``variant`` or ``experiment`` attributes
    (verified in flagsmith==6.5.0 models.py L104-L112). This function uses
    ``flag.is_default`` (the SDK's designed signal) rather than
    ``isinstance(flag, DefaultFlag)`` as the primary discriminator, to remain
    robust against minor SDK packaging changes.

    Notes on variant=None
    ----------------------
    ``variant=None`` on a real ``Flag`` is classified as ``NOT_REPORTED``.
    The SDK never maps ``None`` to ``"control"``; RAMPART preserves the
    absence faithfully.
    """
    # ── Reserved label guard ────────────────────────────────────────────────
    # _RESERVED_LABELS are strings used internally by RAMPART's classification
    # logic (e.g. "default", "disabled"). If a caller accidentally includes one
    # in allowed_variants, an ASSIGNED flag could produce a variant_label that
    # is indistinguishable from a classification-state label in Prometheus
    # queries. Fail fast with a clear error rather than silently producing
    # ambiguous metrics.
    _reserved_overlap = allowed_variants & _RESERVED_LABELS
    if _reserved_overlap:
        raise ValueError(
            f"allowed_variants contains reserved metric label(s): "
            f"{sorted(_reserved_overlap)}. "
            "These strings are used internally by RAMPART's classification "
            "logic and must not be used as experiment variant keys. "
            f"Full set of reserved labels: {sorted(_RESERVED_LABELS)}"
        )

    # ── DefaultFlag path ───────────────────────────────────────────────────
    # is_default=True is the SDK-defined signal for DefaultFlag results.
    # DefaultFlag does NOT define variant, experiment, feature_id, or
    # feature_name (verified: flagsmith==6.5.0 models.py L104-L112).
    # Using getattr guards against any SDK build where the attribute is absent.
    if getattr(flag, "is_default", False):
        return EvaluationSnapshot(
            feature_name=feature_name,
            state=VariantState.DEFAULT,
            variant_label=VariantState.DEFAULT.value,
            enabled=bool(getattr(flag, "enabled", False)),
            experiment_id="none",
            is_default=True,
            evaluation_source=evaluation_source,
        )

    # ── Real Flag path ──────────────────────────────────────────────────────
    # is_default is False; the flag is a genuine evaluation result.
    # Direct attribute access is safe: Flag is verified to have these fields.
    enabled: bool = bool(flag.enabled)  # type: ignore[union-attr]
    raw_variant: str | None = flag.variant  # type: ignore[union-attr]

    # Experiment ID: present only on real identity evaluations that carry
    # metadata. Environment-only local evaluations strip experiment metadata
    # (verified: flagsmith==6.5.0 local_evaluation.py L62-L75).
    experiment = flag.experiment  # type: ignore[union-attr]
    experiment_id: str = str(experiment.id) if experiment is not None else "none"

    # ── Disabled ────────────────────────────────────────────────────────────
    if not enabled:
        # The raw variant is intentionally not stored as a Prometheus label
        # for disabled flags. Including it would make disabled-flag
        # observations indistinguishable from treatment exposures in PromQL
        # queries (e.g. `variant="treatment_a"` would appear for both a
        # live treatment and a treatment that was disabled mid-experiment).
        # experiment_id IS preserved so callers can correlate with the
        # Flagsmith experiment API when investigating disabled assignments.
        return EvaluationSnapshot(
            feature_name=feature_name,
            state=VariantState.DISABLED,
            variant_label=VariantState.DISABLED.value,
            enabled=False,
            experiment_id=experiment_id,
            is_default=False,
            evaluation_source=evaluation_source,
        )

    # ── Assigned ────────────────────────────────────────────────────────────
    if raw_variant is not None:
        # Validate the SDK-returned variant key against the caller-configured
        # allowlist. An unrecognised key is never passed through as a raw label.
        variant_label = (
            raw_variant if raw_variant in allowed_variants else "unrecognised"
        )
        return EvaluationSnapshot(
            feature_name=feature_name,
            state=VariantState.ASSIGNED,
            variant_label=variant_label,
            enabled=True,
            experiment_id=experiment_id,
            is_default=False,
            evaluation_source=evaluation_source,
        )

    # ── Not reported ────────────────────────────────────────────────────────
    # enabled=True, variant=None: non-multivariate flag, or the SDK did not
    # assign a named variant. Never relabelled as "control".
    return EvaluationSnapshot(
        feature_name=feature_name,
        state=VariantState.NOT_REPORTED,
        variant_label=VariantState.NOT_REPORTED.value,
        enabled=True,
        experiment_id=experiment_id,
        is_default=False,
        evaluation_source=evaluation_source,
    )

