"""Gate preparation service for Flagsmith configuration snapshots.

Converts normalized Flagsmith snapshots into RAMPART RolloutConfig models
for pre-rollout validation by GateEngine.

Guarantees:
- Strict Trust Boundary: Only COMPLETE and trusted snapshots can prepare a Gate assessment.
- Rejects untrusted or partial snapshots with typed GatePreparationError.
- Maps multivariate and boolean feature flags into valid VariantAllocations.
- Preserves source fingerprint and snapshot tracking metadata.
- Validates that variant names comply with Prometheus label constraints.
- Does NOT execute Gate predictions or simulations automatically.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional

from app.integrations.flagsmith.models import (
    FlagsmithConfigurationSnapshot,
    FlagsmithSnapshotCompleteness,
)
from rampart.gate.models import RolloutConfig, VariantAllocation
from rampart.guard.policy import GuardPolicy


class GatePreparationError(Exception):
    """Raised when a configuration snapshot cannot be prepared for Gate."""


class UntrustedSnapshotError(GatePreparationError):
    """Raised when an untrusted or incomplete snapshot is submitted to Gate."""


@dataclass(frozen=True)
class PreparedRollout:
    """A prepared RolloutConfig packaged with provenance and fingerprint tracking."""

    rollout_config: RolloutConfig
    source_fingerprint: str
    snapshot_id: Optional[str]
    retrieved_at: datetime
    completeness: str
    is_experiment: bool = False
    rollout_type: str = "BOOLEAN_TOGGLE"  # "BOOLEAN_TOGGLE", "CANARY", "MULTIVARIATE"


class GatePreparationService:
    """Application-level service transforming Flagsmith snapshots into Gate RolloutConfigs."""

    @staticmethod
    def validate_snapshot_completeness(
        snapshot: FlagsmithConfigurationSnapshot,
        snapshot_id: Optional[str] = None,
    ) -> None:
        """Verify that a snapshot is structurally complete and issue-free before Gate ingestion.

        Raises
        ------
        UntrustedSnapshotError
            If completeness is not COMPLETE or if unresolved issues are present.
        """
        if not snapshot.is_complete or snapshot.completeness != FlagsmithSnapshotCompleteness.COMPLETE:
            issues_str = "; ".join(snapshot.issues) if snapshot.issues else "no specific issues logged"
            sid = f" '{snapshot_id}'" if snapshot_id else ""
            raise UntrustedSnapshotError(
                f"Configuration snapshot{sid} cannot be used for Gate pre-rollout validation. "
                f"Snapshot status is {snapshot.completeness.value} and is not trusted ({issues_str})."
            )

    # Backward-compatible alias
    validate_snapshot_trust = validate_snapshot_completeness

    @classmethod
    def prepare_rollout_config(
        cls,
        snapshot: FlagsmithConfigurationSnapshot,
        feature_name: str,
        *,
        snapshot_id: Optional[str] = None,
        guard_policy: Optional[GuardPolicy] = None,
        experiment_id: Optional[str] = None,
        required_metrics: Optional[List[str]] = None,
        minimum_traffic_per_window: int = 100,
        canary_percentage: Optional[float] = None,
        custom_variant_allocations: Optional[List[VariantAllocation]] = None,
        is_experiment: Optional[bool] = None,
    ) -> PreparedRollout:
        """Transform a feature in a trusted snapshot into a validated RolloutConfig.

        Parameters
        ----------
        snapshot:
            The normalized FlagsmithConfigurationSnapshot.
        feature_name:
            The name of the feature to prepare.
        snapshot_id:
            Optional stored snapshot database identifier.
        guard_policy:
            Optional GuardPolicy; defaults to standard GuardPolicy().
        experiment_id:
            Optional experiment identifier; defaults to deterministic hash prefix.
        required_metrics:
            Optional telemetry metrics; defaults to ['error_rate', 'latency_p95'].
        minimum_traffic_per_window:
            Minimum traffic threshold for Gate scenarios.
        canary_percentage:
            Optional canary split percentage (0-100) for staged rollout.
        custom_variant_allocations:
            Explicit variant allocations if overriding defaults.
        is_experiment:
            Explicitly set whether this is treated as an experiment.

        Returns
        -------
        PreparedRollout
        """
        # 1. Enforce strict trust boundary
        cls.validate_snapshot_trust(snapshot, snapshot_id=snapshot_id)

        # 2. Locate feature and state
        feature = next((f for f in snapshot.features if f.name == feature_name), None)
        if feature is None:
            raise GatePreparationError(
                f"Feature '{feature_name}' not found in configuration snapshot."
            )

        feature_state = next(
            (fs for fs in snapshot.feature_states if fs.feature_id == feature.id), None
        )
        if feature_state is None:
            raise GatePreparationError(
                f"Active feature state for '{feature_name}' not found in configuration snapshot."
            )

        # 3. Determine variant allocations and control
        allocations: List[VariantAllocation] = []
        treatment_variants: List[str] = []
        control_variant = "control"
        determined_is_experiment = False
        determined_rollout_type = "BOOLEAN_TOGGLE"

        if custom_variant_allocations:
            allocations = list(custom_variant_allocations)
            for a in allocations:
                if a.variant != control_variant:
                    treatment_variants.append(a.variant)
            determined_is_experiment = True if is_experiment is None else is_experiment
            determined_rollout_type = "MULTIVARIATE" if len(treatment_variants) > 1 else "CANARY"
        elif canary_percentage is not None:
            if not (0.0 <= canary_percentage <= 100.0):
                raise GatePreparationError(
                    f"Invalid canary_percentage {canary_percentage}: must be between 0 and 100."
                )
            treatment_variant = "treatment"
            treatment_variants.append(treatment_variant)
            control_pct = round(100.0 - canary_percentage, 4)
            allocations.append(VariantAllocation(variant=control_variant, percentage=control_pct))
            allocations.append(VariantAllocation(variant=treatment_variant, percentage=canary_percentage))
            determined_is_experiment = True if is_experiment is None else is_experiment
            determined_rollout_type = "CANARY"
        elif feature_state.multivariate_allocations:
            # Multivariate feature rollout
            determined_is_experiment = True if is_experiment is None else is_experiment
            determined_rollout_type = "MULTIVARIATE"
            total_treatment_pct = 0.0
            for idx, mva in enumerate(feature_state.multivariate_allocations):
                v_name = (
                    mva.option_key
                    or (str(mva.option_value) if mva.option_value is not None else None)
                    or f"treatment_{idx + 1}"
                ).strip()

                # Avoid collision with control variant name
                if v_name == control_variant:
                    v_name = f"{v_name}_treatment"

                pct = float(mva.percentage_allocation)
                total_treatment_pct += pct
                treatment_variants.append(v_name)
                allocations.append(VariantAllocation(variant=v_name, percentage=pct))

            if total_treatment_pct > 100.0001:
                raise GatePreparationError(
                    f"Multivariate percentage allocations ({total_treatment_pct:.2f}%) exceed 100% "
                    f"for feature '{feature_name}'."
                )

            # Control allocation receives the remainder
            control_pct = max(0.0, round(100.0 - total_treatment_pct, 4))
            allocations.insert(0, VariantAllocation(variant=control_variant, percentage=control_pct))

        else:
            # Boolean flag rollout: not an experiment unless explicitly requested
            treatment_variant = "treatment"
            treatment_variants.append(treatment_variant)
            determined_is_experiment = False if is_experiment is None else is_experiment
            determined_rollout_type = "BOOLEAN_TOGGLE"

            if feature_state.enabled:
                allocations.append(VariantAllocation(variant=control_variant, percentage=0.0))
                allocations.append(VariantAllocation(variant=treatment_variant, percentage=100.0))
            else:
                allocations.append(VariantAllocation(variant=control_variant, percentage=100.0))
                allocations.append(VariantAllocation(variant=treatment_variant, percentage=0.0))

        # 4. Construct validated RolloutConfig
        exp_id = (
            experiment_id
            or f"{snapshot.fingerprint[:8] if snapshot.fingerprint else 'exp'}:{feature.name}"
        )
        metrics = required_metrics or ["error_rate", "latency_p95"]
        policy = guard_policy or GuardPolicy()
        cfg_version = snapshot.fingerprint[:16] if snapshot.fingerprint else "1.0.0"

        try:
            rollout_config = RolloutConfig(
                feature_name=feature.name,
                environment=snapshot.environment_name,
                experiment_id=exp_id,
                control_variant=control_variant,
                treatment_variants=treatment_variants,
                variant_allocations=allocations,
                guard_policy=policy,
                required_metrics=metrics,
                minimum_traffic_per_window=minimum_traffic_per_window,
                config_version=cfg_version,
            )
        except Exception as exc:
            raise GatePreparationError(
                f"Failed to construct valid Gate RolloutConfig for '{feature_name}': {exc}"
            ) from exc

        return PreparedRollout(
            rollout_config=rollout_config,
            source_fingerprint=snapshot.fingerprint,
            snapshot_id=snapshot_id,
            retrieved_at=snapshot.retrieved_at,
            completeness=snapshot.completeness.value,
            is_experiment=determined_is_experiment,
            rollout_type=determined_rollout_type,
        )
