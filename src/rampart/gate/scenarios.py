"""Deterministic failure scenario runner for RAMPART Gate.

Executes predefined failure scenarios through the real GuardEngine:
- NORMAL_ROLLOUT: Baseline healthy conditions (expects HEALTHY).
- ERROR_RATE_DEGRADATION: Severe error rate degradation (expects AT_RISK or CRITICAL).
- LATENCY_DEGRADATION: Severe p95 latency degradation (expects AT_RISK or CRITICAL).
- INSUFFICIENT_TRAFFIC: Low traffic volume below evidence thresholds (expects INSUFFICIENT_EVIDENCE).
- STALE_METRICS: Telemetry freshness lag exceeding thresholds (expects INSUFFICIENT_EVIDENCE).
- MISSING_MONITORING: Required metrics omitted from observation (expects INSUFFICIENT_EVIDENCE).

Each scenario uses an independent GuardState instance to prevent state leakage.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from rampart.gate.models import RolloutConfig, ScenarioId, ScenarioResult
from rampart.guard.engine import GuardEngine
from rampart.guard.models import GuardStatus, NormalizedObservation
from rampart.guard.state import GuardState


def run_scenario(
    scenario_id: ScenarioId,
    config: RolloutConfig,
    now: datetime | None = None,
) -> ScenarioResult:
    """Execute a single predefined scenario through GuardEngine using isolated state.

    Parameters
    ----------
    scenario_id:
        The scenario to simulate.
    config:
        The proposed RolloutConfig containing guard_policy and variant definitions.
    now:
        Optional reference timestamp (must be UTC). Defaults to datetime.now(timezone.utc).

    Returns
    -------
    ScenarioResult
        Deterministic result of the Guard simulation.
    """
    eval_time = now or datetime.now(timezone.utc)
    if eval_time.tzinfo is None:
        eval_time = eval_time.replace(tzinfo=timezone.utc)

    # Isolated fresh state for this scenario
    state = GuardState.initialize(
        feature_name=config.feature_name,
        experiment_id=config.experiment_id,
    )
    guard_engine = GuardEngine(policy=config.guard_policy)
    treatment_var = config.treatment_variants[0]

    window_end = eval_time - timedelta(seconds=10)
    window_start = window_end - timedelta(seconds=300)

    if scenario_id == ScenarioId.NORMAL_ROLLOUT:
        desc = "Baseline healthy conditions across control and treatment variants."
        sim_chars: dict[str, Any] = {
            "control_sample_count": 500,
            "treatment_sample_count": 500,
            "control_error_rate": 0.01,
            "treatment_error_rate": 0.01,
            "control_p95_latency_ms": 150.0,
            "treatment_p95_latency_ms": 150.0,
            "freshness_seconds": 10.0,
        }
        obs = NormalizedObservation(
            feature_name=config.feature_name,
            experiment_id=config.experiment_id,
            control_variant=config.control_variant,
            treatment_variant=treatment_var,
            window_start=window_start,
            window_end=window_end,
            evaluated_at=eval_time,
            control_sample_count=500,
            treatment_sample_count=500,
            control_error_count=5,
            treatment_error_count=5,
            control_error_rate=0.01,
            treatment_error_rate=0.01,
            control_p95_latency_ms=150.0,
            treatment_p95_latency_ms=150.0,
            data_freshness_seconds=10.0,
        )
        expected_status = GuardStatus.HEALTHY
        assessment, _ = guard_engine.evaluate(obs, state)
        passed = assessment.status == expected_status

    elif scenario_id == ScenarioId.ERROR_RATE_DEGRADATION:
        desc = "Severe error rate degradation in treatment variant relative to control."
        sim_chars = {
            "control_sample_count": 500,
            "treatment_sample_count": 500,
            "control_error_rate": 0.01,
            "treatment_error_rate": 0.15,
            "control_p95_latency_ms": 150.0,
            "treatment_p95_latency_ms": 150.0,
            "freshness_seconds": 10.0,
        }
        obs = NormalizedObservation(
            feature_name=config.feature_name,
            experiment_id=config.experiment_id,
            control_variant=config.control_variant,
            treatment_variant=treatment_var,
            window_start=window_start,
            window_end=window_end,
            evaluated_at=eval_time,
            control_sample_count=500,
            treatment_sample_count=500,
            control_error_count=5,
            treatment_error_count=75,
            control_error_rate=0.01,
            treatment_error_rate=0.15,
            control_p95_latency_ms=150.0,
            treatment_p95_latency_ms=150.0,
            data_freshness_seconds=10.0,
        )
        expected_status = (
            GuardStatus.CRITICAL
            if config.guard_policy.consecutive_breaches_required == 1
            else GuardStatus.AT_RISK
        )
        assessment, _ = guard_engine.evaluate(obs, state)
        passed = assessment.status in (GuardStatus.AT_RISK, GuardStatus.CRITICAL)

    elif scenario_id == ScenarioId.LATENCY_DEGRADATION:
        desc = "Severe p95 latency degradation in treatment variant relative to control."
        sim_chars = {
            "control_sample_count": 500,
            "treatment_sample_count": 500,
            "control_error_rate": 0.01,
            "treatment_error_rate": 0.01,
            "control_p95_latency_ms": 150.0,
            "treatment_p95_latency_ms": 600.0,
            "freshness_seconds": 10.0,
        }
        obs = NormalizedObservation(
            feature_name=config.feature_name,
            experiment_id=config.experiment_id,
            control_variant=config.control_variant,
            treatment_variant=treatment_var,
            window_start=window_start,
            window_end=window_end,
            evaluated_at=eval_time,
            control_sample_count=500,
            treatment_sample_count=500,
            control_error_count=5,
            treatment_error_count=5,
            control_error_rate=0.01,
            treatment_error_rate=0.01,
            control_p95_latency_ms=150.0,
            treatment_p95_latency_ms=600.0,
            data_freshness_seconds=10.0,
        )
        expected_status = (
            GuardStatus.CRITICAL
            if config.guard_policy.consecutive_breaches_required == 1
            else GuardStatus.AT_RISK
        )
        assessment, _ = guard_engine.evaluate(obs, state)
        passed = assessment.status in (GuardStatus.AT_RISK, GuardStatus.CRITICAL)

    elif scenario_id == ScenarioId.INSUFFICIENT_TRAFFIC:
        desc = "Low sample count below Guard policy evidence requirements."
        min_ctrl = config.guard_policy.evidence.min_control_samples
        low_count = max(1, min_ctrl // 5)
        sim_chars = {
            "control_sample_count": low_count,
            "treatment_sample_count": low_count,
            "min_required": min_ctrl,
            "freshness_seconds": 10.0,
        }
        obs = NormalizedObservation(
            feature_name=config.feature_name,
            experiment_id=config.experiment_id,
            control_variant=config.control_variant,
            treatment_variant=treatment_var,
            window_start=window_start,
            window_end=window_end,
            evaluated_at=eval_time,
            control_sample_count=low_count,
            treatment_sample_count=low_count,
            control_error_count=0,
            treatment_error_count=0,
            control_error_rate=0.0,
            treatment_error_rate=0.0,
            control_p95_latency_ms=150.0,
            treatment_p95_latency_ms=150.0,
            data_freshness_seconds=10.0,
        )
        expected_status = GuardStatus.INSUFFICIENT_EVIDENCE
        assessment, _ = guard_engine.evaluate(obs, state)
        passed = assessment.status == expected_status

    elif scenario_id == ScenarioId.STALE_METRICS:
        desc = "Metrics timestamp lag exceeds Guard policy staleness threshold."
        stale_seconds = config.guard_policy.evidence.max_metric_staleness_seconds + 300.0
        stale_end = eval_time - timedelta(seconds=stale_seconds)
        stale_start = stale_end - timedelta(seconds=300)
        sim_chars = {
            "data_freshness_seconds": stale_seconds,
            "max_staleness_seconds": config.guard_policy.evidence.max_metric_staleness_seconds,
        }
        obs = NormalizedObservation(
            feature_name=config.feature_name,
            experiment_id=config.experiment_id,
            control_variant=config.control_variant,
            treatment_variant=treatment_var,
            window_start=stale_start,
            window_end=stale_end,
            evaluated_at=eval_time,
            control_sample_count=500,
            treatment_sample_count=500,
            control_error_count=5,
            treatment_error_count=5,
            control_error_rate=0.01,
            treatment_error_rate=0.01,
            control_p95_latency_ms=150.0,
            treatment_p95_latency_ms=150.0,
            data_freshness_seconds=stale_seconds,
        )
        expected_status = GuardStatus.INSUFFICIENT_EVIDENCE
        assessment, _ = guard_engine.evaluate(obs, state)
        passed = assessment.status == expected_status

    elif scenario_id == ScenarioId.MISSING_MONITORING:
        desc = "Required error rate metrics completely missing from observation."
        sim_chars = {
            "control_error_rate": None,
            "treatment_error_rate": None,
            "require_error_metrics": config.guard_policy.evidence.require_error_metrics,
        }
        obs = NormalizedObservation(
            feature_name=config.feature_name,
            experiment_id=config.experiment_id,
            control_variant=config.control_variant,
            treatment_variant=treatment_var,
            window_start=window_start,
            window_end=window_end,
            evaluated_at=eval_time,
            control_sample_count=500,
            treatment_sample_count=500,
            control_error_count=None,
            treatment_error_count=None,
            control_error_rate=None,
            treatment_error_rate=None,
            control_p95_latency_ms=150.0,
            treatment_p95_latency_ms=150.0,
            data_freshness_seconds=10.0,
        )
        expected_status = GuardStatus.INSUFFICIENT_EVIDENCE
        assessment, _ = guard_engine.evaluate(obs, state)
        passed = assessment.status == expected_status

    else:
        raise ValueError(f"Unknown scenario_id: {scenario_id}")

    explanation = (
        f"Guard simulated {scenario_id.value}: expected {expected_status.value}, "
        f"got {assessment.status.value}. Recommendation: {assessment.recommendation.value}. "
        f"Passed: {passed}."
    )

    return ScenarioResult(
        scenario_id=scenario_id,
        description=desc,
        simulated_characteristics=sim_chars,
        expected_guard_status=expected_status,
        actual_guard_status=assessment.status,
        passed=passed,
        explanation=explanation,
    )


def execute_all_scenarios(
    config: RolloutConfig,
    now: datetime | None = None,
) -> list[ScenarioResult]:
    """Execute all predefined failure scenarios in order for the given configuration.

    Parameters
    ----------
    config:
        The proposed RolloutConfig to test.
    now:
        Optional UTC timestamp for evaluation.

    Returns
    -------
    list[ScenarioResult]
        Outcomes for all 6 predefined failure scenarios.
    """
    scenarios_to_run = [
        ScenarioId.NORMAL_ROLLOUT,
        ScenarioId.ERROR_RATE_DEGRADATION,
        ScenarioId.LATENCY_DEGRADATION,
        ScenarioId.INSUFFICIENT_TRAFFIC,
        ScenarioId.STALE_METRICS,
        ScenarioId.MISSING_MONITORING,
    ]
    return [run_scenario(sc_id, config, now=now) for sc_id in scenarios_to_run]

