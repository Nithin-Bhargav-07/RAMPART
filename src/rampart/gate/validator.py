"""Configuration validator for RAMPART Gate.

Performs static validation of proposed RolloutConfig instances:
- Total traffic allocation bounds and unassigned traffic warnings.
- Variant declaration consistency (control vs treatments vs allocations).
- Allowlist verification against approved feature flags and variant names.
- Protection against Prometheus reserved labels.
- Minimum traffic threshold alignment with Guard evidence policy.
- Required metric consistency with Guard policy requirements.
"""

from __future__ import annotations

from typing import Iterable

from rampart.gate.models import ConfigValidationResult, RolloutConfig, ValidationIssue

# Reserved Prometheus metric labels that must not be used as variant identifiers
_PROMETHEUS_RESERVED_LABELS = frozenset(
    {"__name__", "job", "instance", "le", "quantile"}
)


def validate_configuration(
    config: RolloutConfig,
    allowed_features: Iterable[str] | None = None,
    allowed_variants: Iterable[str] | None = None,
) -> ConfigValidationResult:
    """Perform comprehensive static validation of a proposed rollout configuration.

    Parameters
    ----------
    config:
        The proposed RolloutConfig to evaluate.
    allowed_features:
        Optional allowlist of approved feature flag names.
    allowed_variants:
        Optional allowlist of approved variant names.

    Returns
    -------
    ConfigValidationResult
        Structured validation outcome with errors and warnings.
    """
    errors: list[ValidationIssue] = []
    warnings: list[ValidationIssue] = []

    allowed_feature_set = frozenset(allowed_features) if allowed_features is not None else None
    allowed_variant_set = frozenset(allowed_variants) if allowed_variants is not None else None

    # 1. Feature name allowlist check
    if allowed_feature_set is not None and config.feature_name not in allowed_feature_set:
        errors.append(
            ValidationIssue(
                field="feature_name",
                issue_type="ERROR",
                message=(
                    f"Feature '{config.feature_name}' is not in the approved "
                    "allowed_features registry."
                ),
            )
        )

    # 2. Variant consistency and reserved names
    declared_variants = {config.control_variant} | set(config.treatment_variants)

    # Reserved label check
    for v in declared_variants:
        if v in _PROMETHEUS_RESERVED_LABELS or v.startswith("__"):
            errors.append(
                ValidationIssue(
                    field="variant",
                    issue_type="ERROR",
                    message=(
                        f"Variant '{v}' is or starts with a reserved Prometheus label name, "
                        "which is forbidden."
                    ),
                )
            )

    # Variant allowlist check
    if allowed_variant_set is not None:
        if config.control_variant not in allowed_variant_set:
            errors.append(
                ValidationIssue(
                    field="control_variant",
                    issue_type="ERROR",
                    message=(
                        f"Control variant '{config.control_variant}' is not in the "
                        "approved allowed_variants registry."
                    ),
                )
            )
        for tv in config.treatment_variants:
            if tv not in allowed_variant_set:
                errors.append(
                    ValidationIssue(
                        field="treatment_variants",
                        issue_type="ERROR",
                        message=(
                            f"Treatment variant '{tv}' is not in the approved "
                            "allowed_variants registry."
                        ),
                    )
                )

    # 3. Allocation consistency
    total_pct = sum(va.percentage for va in config.variant_allocations)

    if total_pct > 100.0001:
        errors.append(
            ValidationIssue(
                field="variant_allocations",
                issue_type="ERROR",
                message=f"Total variant allocation ({total_pct:.2f}%) exceeds 100.0%.",
            )
        )
    elif total_pct < 99.9999:
        warnings.append(
            ValidationIssue(
                field="variant_allocations",
                issue_type="WARNING",
                message=(
                    f"Total variant allocation ({total_pct:.2f}%) is less than 100.0%. "
                    f"Remaining traffic ({100.0 - total_pct:.2f}%) will receive default or fallback treatment."
                ),
            )
        )

    allocated_variant_names: set[str] = set()
    for va in config.variant_allocations:
        allocated_variant_names.add(va.variant)
        if va.variant not in declared_variants:
            errors.append(
                ValidationIssue(
                    field="variant_allocations",
                    issue_type="ERROR",
                    message=(
                        f"Allocation references undeclared variant '{va.variant}' "
                        f"(declared variants: {sorted(declared_variants)})."
                    ),
                )
            )
        if va.percentage == 0.0:
            warnings.append(
                ValidationIssue(
                    field="variant_allocations",
                    issue_type="WARNING",
                    message=f"Variant '{va.variant}' is allocated 0.0% traffic.",
                )
            )

    # Check for unallocated treatments
    for tv in config.treatment_variants:
        if tv not in allocated_variant_names:
            warnings.append(
                ValidationIssue(
                    field="treatment_variants",
                    issue_type="WARNING",
                    message=(
                        f"Treatment variant '{tv}' is declared but not assigned any allocation "
                        "in variant_allocations."
                    ),
                )
            )

    # 4. Traffic threshold alignment with Guard evidence policy
    req_samples = (
        config.guard_policy.evidence.min_control_samples
        + config.guard_policy.evidence.min_treatment_samples
    )
    if config.minimum_traffic_per_window < req_samples:
        warnings.append(
            ValidationIssue(
                field="minimum_traffic_per_window",
                issue_type="WARNING",
                message=(
                    f"minimum_traffic_per_window ({config.minimum_traffic_per_window}) is less than "
                    f"the sum of Guard evidence sample requirements ({req_samples} total samples: "
                    f"control={config.guard_policy.evidence.min_control_samples}, "
                    f"treatment={config.guard_policy.evidence.min_treatment_samples}). "
                    "Evaluation windows may frequently produce INSUFFICIENT_EVIDENCE."
                ),
            )
        )

    # 5. Required metrics consistency with Guard policy
    if not config.required_metrics:
        errors.append(
            ValidationIssue(
                field="required_metrics",
                issue_type="ERROR",
                message="required_metrics list cannot be empty.",
            )
        )
    else:
        req_set = set(config.required_metrics)
        if config.guard_policy.evidence.require_error_metrics and "error_rate" not in req_set:
            errors.append(
                ValidationIssue(
                    field="required_metrics",
                    issue_type="ERROR",
                    message=(
                        "Guard evidence policy has require_error_metrics=True, but 'error_rate' "
                        "is not included in required_metrics."
                    ),
                )
            )
        if config.guard_policy.evidence.require_latency_metrics and "latency_p95" not in req_set:
            errors.append(
                ValidationIssue(
                    field="required_metrics",
                    issue_type="ERROR",
                    message=(
                        "Guard evidence policy has require_latency_metrics=True, but 'latency_p95' "
                        "is not included in required_metrics."
                    ),
                )
            )

    return ConfigValidationResult(
        is_valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
    )

