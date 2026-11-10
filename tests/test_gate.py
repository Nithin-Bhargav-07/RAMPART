"""Tests for RAMPART Component 4 — Gate: Pre-Rollout Validation Engine."""

from __future__ import annotations

import json
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from rampart.gate.engine import GateEngine
from rampart.gate.models import (
    GateStatus,
    MetricReadiness,
    ReadinessStatus,
    RolloutConfig,
    ScenarioId,
    VariantAllocation,
)
from rampart.gate.readiness import validate_monitoring_readiness
from rampart.gate.scenarios import execute_all_scenarios, run_scenario
from rampart.gate.validator import validate_configuration
from rampart.guard.models import GuardStatus
from rampart.guard.policy import EvidencePolicy, GuardPolicy


# ── Fixtures & Helpers ────────────────────────────────────────────────────────

def make_valid_rollout_config(
    feature_name: str = "checkout_v2",
    environment: str = "production",
    experiment_id: str = "exp_checkout_001",
    control_variant: str = "control",
    treatment_variants: list[str] | None = None,
    variant_allocations: list[VariantAllocation] | None = None,
    guard_policy: GuardPolicy | None = None,
    required_metrics: list[str] | None = None,
    minimum_traffic: int = 500,
) -> RolloutConfig:
    """Helper to construct a valid RolloutConfig."""
    treatments = treatment_variants or ["treatment"]
    allocations = variant_allocations or [
        VariantAllocation(variant="control", percentage=50.0),
        VariantAllocation(variant="treatment", percentage=50.0),
    ]
    req_metrics = (
        ["error_rate", "latency_p95"]
        if required_metrics is None
        else required_metrics
    )
    return RolloutConfig(
        feature_name=feature_name,
        environment=environment,
        experiment_id=experiment_id,
        control_variant=control_variant,
        treatment_variants=treatments,
        variant_allocations=allocations,
        guard_policy=guard_policy or GuardPolicy(),
        required_metrics=req_metrics,
        minimum_traffic_per_window=minimum_traffic,
        config_version="1.0.0",
    )


# ── 1. RolloutConfig Model Tests ─────────────────────────────────────────────

class TestRolloutConfigModel:
    def test_valid_rollout_config_creation(self) -> None:
        config = make_valid_rollout_config()
        assert config.feature_name == "checkout_v2"
        assert config.control_variant == "control"
        assert config.treatment_variants == ["treatment"]
        assert len(config.variant_allocations) == 2
        assert config.config_fingerprint is not None
        assert len(config.config_fingerprint) == 64  # SHA-256 hex string

    def test_sensitive_patterns_in_feature_name_rejected(self) -> None:
        with pytest.raises(ValidationError, match="potentially sensitive pattern"):
            make_valid_rollout_config(feature_name="user_alice@example.com_feature")

    def test_sensitive_patterns_in_environment_rejected(self) -> None:
        with pytest.raises(ValidationError, match="potentially sensitive pattern"):
            make_valid_rollout_config(environment="https://evil.com/env")

    def test_sensitive_patterns_in_experiment_id_rejected(self) -> None:
        with pytest.raises(ValidationError, match="potentially sensitive pattern"):
            make_valid_rollout_config(experiment_id="exp_sk_live_123456789")

    def test_sensitive_patterns_in_variants_rejected(self) -> None:
        with pytest.raises(ValidationError, match="potentially sensitive pattern"):
            make_valid_rollout_config(control_variant="admin@corp.internal")

        with pytest.raises(ValidationError, match="potentially sensitive pattern"):
            make_valid_rollout_config(treatment_variants=["bearer sk_test_secret"])

        with pytest.raises(ValidationError, match="potentially sensitive pattern"):
            VariantAllocation(variant="john.doe@company.org", percentage=10.0)

    def test_control_in_treatment_variants_rejected(self) -> None:
        with pytest.raises(ValidationError, match="control_variant 'control' cannot also be in treatment_variants"):
            make_valid_rollout_config(
                control_variant="control",
                treatment_variants=["control", "treatment_b"],
            )

    def test_duplicate_treatment_variants_rejected(self) -> None:
        with pytest.raises(ValidationError, match="treatment_variants list must contain unique variants"):
            make_valid_rollout_config(
                treatment_variants=["treatment_a", "treatment_a"],
                variant_allocations=[
                    VariantAllocation(variant="control", percentage=50.0),
                    VariantAllocation(variant="treatment_a", percentage=50.0),
                ],
            )

    def test_allocations_exceeding_100_percent_rejected(self) -> None:
        with pytest.raises(ValidationError, match="exceeds 100%"):
            make_valid_rollout_config(
                variant_allocations=[
                    VariantAllocation(variant="control", percentage=60.0),
                    VariantAllocation(variant="treatment", percentage=50.0),
                ]
            )

    def test_duplicate_variants_in_allocations_rejected(self) -> None:
        with pytest.raises(ValidationError, match="duplicate variant entries"):
            make_valid_rollout_config(
                variant_allocations=[
                    VariantAllocation(variant="control", percentage=30.0),
                    VariantAllocation(variant="control", percentage=20.0),
                    VariantAllocation(variant="treatment", percentage=50.0),
                ]
            )

    def test_deterministic_config_fingerprint(self) -> None:
        cfg1 = make_valid_rollout_config()
        cfg2 = make_valid_rollout_config()
        assert cfg1.config_fingerprint == cfg2.config_fingerprint

        cfg_diff = make_valid_rollout_config(minimum_traffic=1000)
        assert cfg1.config_fingerprint != cfg_diff.config_fingerprint


# ── 2. Static Configuration Validator Tests ──────────────────────────────────

class TestConfigurationValidator:
    def test_valid_config_passes(self) -> None:
        config = make_valid_rollout_config()
        result = validate_configuration(config)
        assert result.is_valid is True
        assert len(result.errors) == 0

    def test_allocation_less_than_100_percent_issues_warning(self) -> None:
        config = make_valid_rollout_config(
            variant_allocations=[
                VariantAllocation(variant="control", percentage=40.0),
                VariantAllocation(variant="treatment", percentage=40.0),
            ]
        )
        result = validate_configuration(config)
        assert result.is_valid is True
        assert len(result.errors) == 0
        assert any("less than 100.0%" in w.message for w in result.warnings)

    def test_zero_percent_allocation_issues_warning(self) -> None:
        config = make_valid_rollout_config(
            treatment_variants=["treatment_a", "treatment_b"],
            variant_allocations=[
                VariantAllocation(variant="control", percentage=50.0),
                VariantAllocation(variant="treatment_a", percentage=50.0),
                VariantAllocation(variant="treatment_b", percentage=0.0),
            ],
        )
        result = validate_configuration(config)
        assert result.is_valid is True
        assert any("0.0% traffic" in w.message for w in result.warnings)

    def test_unallocated_treatment_issues_warning(self) -> None:
        config = make_valid_rollout_config(
            treatment_variants=["treatment_a", "treatment_b"],
            variant_allocations=[
                VariantAllocation(variant="control", percentage=50.0),
                VariantAllocation(variant="treatment_a", percentage=50.0),
            ],
        )
        result = validate_configuration(config)
        assert result.is_valid is True
        assert any("treatment_b' is declared but not assigned any allocation" in w.message for w in result.warnings)

    def test_allocation_referencing_undeclared_variant_fails(self) -> None:
        # Note: RolloutConfig allows constructing if valid, but here we test validation logic
        # We need to construct RolloutConfig with valid variants, or test validate_configuration
        config = make_valid_rollout_config(
            treatment_variants=["treatment_a"],
            variant_allocations=[
                VariantAllocation(variant="control", percentage=50.0),
                VariantAllocation(variant="treatment_a", percentage=50.0),
            ],
        )
        # Modify internally or test through validator
        object.__setattr__(
            config,
            "variant_allocations",
            [
                VariantAllocation(variant="control", percentage=50.0),
                VariantAllocation(variant="unknown_ghost", percentage=50.0),
            ],
        )
        result = validate_configuration(config)
        assert result.is_valid is False
        assert any("unknown_ghost" in err.message for err in result.errors)

    def test_prometheus_reserved_label_as_variant_fails(self) -> None:
        with pytest.raises(ValidationError):
            make_valid_rollout_config(
                treatment_variants=["job"],
                variant_allocations=[
                    VariantAllocation(variant="control", percentage=50.0),
                    VariantAllocation(variant="job", percentage=50.0),
                ],
            )

    def test_feature_allowlist_enforcement(self) -> None:
        config = make_valid_rollout_config(feature_name="beta_feature")
        allowed = frozenset(["alpha_feature", "checkout_v2"])

        result = validate_configuration(config, allowed_features=allowed)
        assert result.is_valid is False
        assert any("not in the approved allowed_features registry" in err.message for err in result.errors)

        result_ok = validate_configuration(config, allowed_features=frozenset(["beta_feature"]))
        assert result_ok.is_valid is True

    def test_variant_allowlist_enforcement(self) -> None:
        config = make_valid_rollout_config(
            control_variant="control",
            treatment_variants=["treatment_custom"],
            variant_allocations=[
                VariantAllocation(variant="control", percentage=50.0),
                VariantAllocation(variant="treatment_custom", percentage=50.0),
            ],
        )
        allowed = frozenset(["control", "treatment_standard"])

        result = validate_configuration(config, allowed_variants=allowed)
        assert result.is_valid is False
        assert any("treatment_custom' is not in the approved allowed_variants registry" in err.message for err in result.errors)

    def test_traffic_below_guard_evidence_requirement_issues_warning(self) -> None:
        policy = GuardPolicy(
            evidence=EvidencePolicy(min_control_samples=200, min_treatment_samples=200)
        )
        config = make_valid_rollout_config(
            guard_policy=policy,
            minimum_traffic=150,  # Below 400 total required
        )
        result = validate_configuration(config)
        assert result.is_valid is True
        assert any("minimum_traffic_per_window" in w.message for w in result.warnings)

    def test_empty_required_metrics_fails(self) -> None:
        config = make_valid_rollout_config(required_metrics=[])
        result = validate_configuration(config)
        assert result.is_valid is False
        assert any("required_metrics list cannot be empty" in err.message for err in result.errors)

    def test_missing_required_policy_metric_fails(self) -> None:
        policy = GuardPolicy(
            evidence=EvidencePolicy(require_error_metrics=True, require_latency_metrics=True)
        )
        config = make_valid_rollout_config(
            guard_policy=policy,
            required_metrics=["error_rate"],  # Missing latency_p95
        )
        result = validate_configuration(config)
        assert result.is_valid is False
        assert any("require_latency_metrics=True" in err.message for err in result.errors)


# ── 3. Monitoring Readiness Validator Tests ──────────────────────────────────

class TestMonitoringReadinessValidator:
    def test_all_metrics_available(self) -> None:
        config = make_valid_rollout_config(required_metrics=["error_rate", "latency_p95"])
        verified = {
            "error_rate": ReadinessStatus.AVAILABLE,
            "latency_p95": ReadinessStatus.AVAILABLE,
        }
        res = validate_monitoring_readiness(config, verified_metrics=verified)
        assert res.overall_status == ReadinessStatus.AVAILABLE
        assert len(res.missing_metrics) == 0
        assert len(res.metrics) == 2

    def test_missing_metric_detected(self) -> None:
        config = make_valid_rollout_config(required_metrics=["error_rate", "latency_p95"])
        verified = {
            "error_rate": ReadinessStatus.AVAILABLE,
            # latency_p95 omitted
        }
        res = validate_monitoring_readiness(config, verified_metrics=verified)
        assert res.overall_status == ReadinessStatus.MISSING
        assert "latency_p95" in res.missing_metrics

    def test_stale_metric_detected(self) -> None:
        config = make_valid_rollout_config(required_metrics=["error_rate", "latency_p95"])
        verified = {
            "error_rate": ReadinessStatus.AVAILABLE,
            "latency_p95": ReadinessStatus.STALE,
        }
        res = validate_monitoring_readiness(config, verified_metrics=verified)
        assert res.overall_status == ReadinessStatus.STALE
        assert any("stale" in w for w in res.warnings)

    def test_unverified_when_no_verifier_or_verified_metrics(self) -> None:
        config = make_valid_rollout_config(required_metrics=["error_rate", "latency_p95"])
        res = validate_monitoring_readiness(config, verified_metrics=None)
        assert res.overall_status == ReadinessStatus.UNVERIFIED
        assert any("unverified" in w for w in res.warnings)

    def test_telemetry_verifier_callable(self) -> None:
        config = make_valid_rollout_config(required_metrics=["error_rate"])

        def verifier(name: str) -> ReadinessStatus:
            return ReadinessStatus.AVAILABLE if name == "error_rate" else ReadinessStatus.MISSING

        res = validate_monitoring_readiness(config, telemetry_verifier=verifier)
        assert res.overall_status == ReadinessStatus.AVAILABLE

    def test_metric_without_variant_attribution_flagged(self) -> None:
        config = make_valid_rollout_config(required_metrics=["error_rate"])
        verified = {
            "error_rate": MetricReadiness(
                metric_name="error_rate",
                status=ReadinessStatus.AVAILABLE,
                distinguishes_variants=False,
                details="Aggregate error rate without variant label.",
            )
        }
        res = validate_monitoring_readiness(config, verified_metrics=verified)
        assert res.overall_status == ReadinessStatus.MISSING
        assert any("variant label attribution" in w for w in res.warnings)


# ── 4. Scenario Validation Tests ─────────────────────────────────────────────

class TestScenarioValidation:
    def test_normal_rollout_scenario_passes(self) -> None:
        config = make_valid_rollout_config()
        res = run_scenario(ScenarioId.NORMAL_ROLLOUT, config)
        assert res.scenario_id == ScenarioId.NORMAL_ROLLOUT
        assert res.expected_guard_status == GuardStatus.HEALTHY
        assert res.actual_guard_status == GuardStatus.HEALTHY
        assert res.passed is True

    def test_error_rate_degradation_scenario_passes(self) -> None:
        config = make_valid_rollout_config()
        res = run_scenario(ScenarioId.ERROR_RATE_DEGRADATION, config)
        assert res.scenario_id == ScenarioId.ERROR_RATE_DEGRADATION
        assert res.actual_guard_status in (GuardStatus.AT_RISK, GuardStatus.CRITICAL)
        assert res.passed is True

    def test_latency_degradation_scenario_passes(self) -> None:
        config = make_valid_rollout_config()
        res = run_scenario(ScenarioId.LATENCY_DEGRADATION, config)
        assert res.scenario_id == ScenarioId.LATENCY_DEGRADATION
        assert res.actual_guard_status in (GuardStatus.AT_RISK, GuardStatus.CRITICAL)
        assert res.passed is True

    def test_insufficient_traffic_scenario_passes(self) -> None:
        config = make_valid_rollout_config()
        res = run_scenario(ScenarioId.INSUFFICIENT_TRAFFIC, config)
        assert res.scenario_id == ScenarioId.INSUFFICIENT_TRAFFIC
        assert res.expected_guard_status == GuardStatus.INSUFFICIENT_EVIDENCE
        assert res.actual_guard_status == GuardStatus.INSUFFICIENT_EVIDENCE
        assert res.passed is True

    def test_stale_metrics_scenario_passes(self) -> None:
        config = make_valid_rollout_config()
        res = run_scenario(ScenarioId.STALE_METRICS, config)
        assert res.scenario_id == ScenarioId.STALE_METRICS
        assert res.expected_guard_status == GuardStatus.INSUFFICIENT_EVIDENCE
        assert res.actual_guard_status == GuardStatus.INSUFFICIENT_EVIDENCE
        assert res.passed is True

    def test_missing_monitoring_scenario_passes(self) -> None:
        config = make_valid_rollout_config()
        res = run_scenario(ScenarioId.MISSING_MONITORING, config)
        assert res.scenario_id == ScenarioId.MISSING_MONITORING
        assert res.expected_guard_status == GuardStatus.INSUFFICIENT_EVIDENCE
        assert res.actual_guard_status == GuardStatus.INSUFFICIENT_EVIDENCE
        assert res.passed is True

    def test_execute_all_scenarios_returns_all_six(self) -> None:
        config = make_valid_rollout_config()
        results = execute_all_scenarios(config)
        assert len(results) == 6
        assert all(r.passed for r in results)
        scenario_ids = [r.scenario_id for r in results]
        assert scenario_ids == [
            ScenarioId.NORMAL_ROLLOUT,
            ScenarioId.ERROR_RATE_DEGRADATION,
            ScenarioId.LATENCY_DEGRADATION,
            ScenarioId.INSUFFICIENT_TRAFFIC,
            ScenarioId.STALE_METRICS,
            ScenarioId.MISSING_MONITORING,
        ]

    def test_state_isolation_between_scenarios(self) -> None:
        # Running an error degradation scenario then a normal rollout scenario
        # must NOT cause the normal scenario to see consecutive breach state
        config = make_valid_rollout_config()
        res_error = run_scenario(ScenarioId.ERROR_RATE_DEGRADATION, config)
        assert res_error.passed is True

        res_normal = run_scenario(ScenarioId.NORMAL_ROLLOUT, config)
        assert res_normal.passed is True
        assert res_normal.actual_guard_status == GuardStatus.HEALTHY


# ── 5. GateEngine Overall Status & Assessment Tests ──────────────────────────

class TestGateEngineOverallStatus:
    def test_ready_status_when_everything_healthy(self) -> None:
        engine = GateEngine()
        config = make_valid_rollout_config()
        verified = {
            "error_rate": ReadinessStatus.AVAILABLE,
            "latency_p95": ReadinessStatus.AVAILABLE,
        }
        assessment = engine.evaluate(config, verified_metrics=verified)
        assert assessment.status == GateStatus.READY
        assert len(assessment.blocking_reasons) == 0
        assert len(assessment.warnings) == 0
        assert assessment.config_validation.is_valid is True
        assert assessment.monitoring_readiness.overall_status == ReadinessStatus.AVAILABLE
        assert all(s.passed for s in assessment.scenario_results)
        assert "READY" in assessment.explanation

    def test_blocked_status_when_config_invalid(self) -> None:
        engine = GateEngine(allowed_features=["allowed_feature_only"])
        config = make_valid_rollout_config(feature_name="unapproved_feature")
        verified = {
            "error_rate": ReadinessStatus.AVAILABLE,
            "latency_p95": ReadinessStatus.AVAILABLE,
        }
        assessment = engine.evaluate(config, verified_metrics=verified)
        assert assessment.status == GateStatus.BLOCKED
        assert any("[CONFIG_ERROR]" in b for b in assessment.blocking_reasons)
        assert "BLOCKED" in assessment.explanation

    def test_blocked_status_when_required_metric_missing(self) -> None:
        engine = GateEngine()
        config = make_valid_rollout_config(required_metrics=["error_rate", "latency_p95"])
        verified = {
            "error_rate": ReadinessStatus.AVAILABLE,
            # latency_p95 missing
        }
        assessment = engine.evaluate(config, verified_metrics=verified)
        assert assessment.status == GateStatus.BLOCKED
        assert any("[MONITORING_MISSING]" in b for b in assessment.blocking_reasons)

    def test_blocked_status_when_metric_lacks_variant_attribution(self) -> None:
        engine = GateEngine()
        config = make_valid_rollout_config(required_metrics=["error_rate"])
        verified = {
            "error_rate": MetricReadiness(
                metric_name="error_rate",
                status=ReadinessStatus.AVAILABLE,
                distinguishes_variants=False,
            )
        }
        assessment = engine.evaluate(config, verified_metrics=verified)
        assert assessment.status == GateStatus.BLOCKED
        assert any("[MONITORING_ATTRIBUTION]" in b for b in assessment.blocking_reasons)

    def test_warning_status_when_unverified_monitoring(self) -> None:
        engine = GateEngine(strict_readiness=False)
        config = make_valid_rollout_config()
        # verified_metrics is None -> unverified telemetry
        assessment = engine.evaluate(config, verified_metrics=None)
        assert assessment.status == GateStatus.WARNING
        assert len(assessment.blocking_reasons) == 0
        assert any("[MONITORING_UNVERIFIED]" in w for w in assessment.warnings)

    def test_blocked_status_when_unverified_monitoring_in_strict_mode(self) -> None:
        engine = GateEngine(strict_readiness=True)
        config = make_valid_rollout_config()
        assessment = engine.evaluate(config, verified_metrics=None)
        assert assessment.status == GateStatus.BLOCKED
        assert any("[MONITORING_UNVERIFIED]" in b for b in assessment.blocking_reasons)

    def test_warning_status_when_stale_monitoring(self) -> None:
        engine = GateEngine(strict_readiness=False)
        config = make_valid_rollout_config()
        verified = {
            "error_rate": ReadinessStatus.AVAILABLE,
            "latency_p95": ReadinessStatus.STALE,
        }
        assessment = engine.evaluate(config, verified_metrics=verified)
        assert assessment.status == GateStatus.WARNING
        assert any("[MONITORING_STALE]" in w for w in assessment.warnings)

    def test_blocked_status_when_stale_monitoring_in_strict_mode(self) -> None:
        engine = GateEngine(strict_readiness=True)
        config = make_valid_rollout_config()
        verified = {
            "error_rate": ReadinessStatus.AVAILABLE,
            "latency_p95": ReadinessStatus.STALE,
        }
        assessment = engine.evaluate(config, verified_metrics=verified)
        assert assessment.status == GateStatus.BLOCKED
        assert any("[MONITORING_STALE]" in b for b in assessment.blocking_reasons)


# ── 6. Security, Determinism, and Serialization Tests ────────────────────────

class TestGateSecurityAndSerialization:
    def test_gate_assessment_json_serialization(self) -> None:
        engine = GateEngine()
        config = make_valid_rollout_config()
        verified = {
            "error_rate": ReadinessStatus.AVAILABLE,
            "latency_p95": ReadinessStatus.AVAILABLE,
        }
        assessment = engine.evaluate(config, verified_metrics=verified)
        raw_json = assessment.model_dump_json()
        data = json.loads(raw_json)

        assert data["feature_name"] == "checkout_v2"
        assert data["status"] == "READY"
        assert data["config_fingerprint"] == config.config_fingerprint
        assert len(data["scenario_results"]) == 6

    def test_gate_assessment_contains_zero_pii(self) -> None:
        engine = GateEngine()
        config = make_valid_rollout_config()
        verified = {
            "error_rate": ReadinessStatus.AVAILABLE,
            "latency_p95": ReadinessStatus.AVAILABLE,
        }
        assessment = engine.evaluate(config, verified_metrics=verified)
        raw_json = assessment.model_dump_json()

        # Verify no credentials, bearer tokens, or emails in JSON
        assert "@" not in raw_json
        assert "bearer" not in raw_json.lower()
        assert "password" not in raw_json.lower()
        assert "secret" not in raw_json.lower()

    def test_deterministic_output_for_identical_evaluations(self) -> None:
        engine = GateEngine()
        config = make_valid_rollout_config()
        verified = {
            "error_rate": ReadinessStatus.AVAILABLE,
            "latency_p95": ReadinessStatus.AVAILABLE,
        }
        fixed_now = datetime(2026, 11, 9, 12, 0, 0, tzinfo=timezone.utc)

        a1 = engine.evaluate(config, verified_metrics=verified, now=fixed_now)
        a2 = engine.evaluate(config, verified_metrics=verified, now=fixed_now)

        assert a1.status == a2.status
        assert a1.config_fingerprint == a2.config_fingerprint
        assert a1.blocking_reasons == a2.blocking_reasons
        assert a1.warnings == a2.warnings
        assert len(a1.scenario_results) == len(a2.scenario_results)
