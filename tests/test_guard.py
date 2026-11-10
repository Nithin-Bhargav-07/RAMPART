"""Tests for RAMPART Guard Risk Assessment Engine (Component 3).

Comprehensive verification of:
- Normalized observation validation and constraints.
- Evidence quality assessment and failure reasons.
- Error-rate policies (healthy, warning, critical, zero-control baseline).
- Latency policies (healthy, warning, critical, baseline floors).
- Combined multi-signal risk aggregation.
- Stateful breach tracking, consecutive breach requirements, and hysteresis recovery.
- Duplicate observation-window deduplication.
- Cooldown behaviour between strong recommendations.
- State serialization and multi-experiment isolation.
- Determinism and zero PII.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from rampart.guard import (
    ErrorRatePolicy,
    EvidencePolicy,
    EvidenceQuality,
    GuardEngine,
    GuardPolicy,
    GuardState,
    GuardStatus,
    LatencyPolicy,
    NormalizedObservation,
    Recommendation,
    RiskSeverity,
    assess_evidence_quality,
    evaluate_error_rate,
    evaluate_latency_p95,
)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _now() -> datetime:
    return datetime.now(timezone.utc)


def _make_obs(
    feature_name: str = "checkout_flow",
    experiment_id: str = "exp_v2",
    control_variant: str = "control",
    treatment_variant: str = "treatment_a",
    window_duration_seconds: float = 300.0,
    end_offset_seconds: float = 10.0,
    control_sample_count: int = 1000,
    treatment_sample_count: int = 1000,
    control_error_count: int | None = None,
    treatment_error_count: int | None = None,
    control_error_rate: float | None = None,
    treatment_error_rate: float | None = None,
    control_p95_latency_ms: float | None = 150.0,
    treatment_p95_latency_ms: float | None = 150.0,
    data_freshness_seconds: float | None = 5.0,
) -> NormalizedObservation:
    now = _now()
    window_end = now - timedelta(seconds=end_offset_seconds)
    window_start = window_end - timedelta(seconds=window_duration_seconds)

    if control_error_count is None and control_error_rate is None:
        control_error_count = 10
    if treatment_error_count is None and treatment_error_rate is None:
        treatment_error_count = 10

    return NormalizedObservation(
        feature_name=feature_name,
        experiment_id=experiment_id,
        control_variant=control_variant,
        treatment_variant=treatment_variant,
        window_start=window_start,
        window_end=window_end,
        evaluated_at=now,
        control_sample_count=control_sample_count,
        treatment_sample_count=treatment_sample_count,
        control_error_count=control_error_count,
        treatment_error_count=treatment_error_count,
        control_error_rate=control_error_rate,
        treatment_error_rate=treatment_error_rate,
        control_p95_latency_ms=control_p95_latency_ms,
        treatment_p95_latency_ms=treatment_p95_latency_ms,
        data_freshness_seconds=data_freshness_seconds,
    )


# ── 1. Normalized Observation Model Tests ─────────────────────────────────────

class TestNormalizedObservationModel:
    """Validation and consistency checks on NormalizedObservation."""

    def test_valid_observation_derived_error_rates(self) -> None:
        obs = _make_obs(
            control_sample_count=1000,
            treatment_sample_count=1000,
            control_error_count=20,
            treatment_error_count=25,
            control_error_rate=None,
            treatment_error_rate=None,
        )
        assert obs.control_error_rate == pytest.approx(0.02)
        assert obs.treatment_error_rate == pytest.approx(0.025)

    def test_naive_timestamp_rejected(self) -> None:
        now_naive = datetime.now()  # no tzinfo
        with pytest.raises(ValidationError, match="timezone-aware"):
            NormalizedObservation(
                feature_name="feat",
                experiment_id="exp",
                control_variant="ctrl",
                treatment_variant="trt",
                window_start=now_naive - timedelta(minutes=5),
                window_end=now_naive,
                evaluated_at=now_naive,
                control_sample_count=100,
                treatment_sample_count=100,
            )

    def test_window_start_after_end_rejected(self) -> None:
        now = _now()
        with pytest.raises(ValidationError, match="window_start.*must be before.*window_end"):
            NormalizedObservation(
                feature_name="feat",
                experiment_id="exp",
                control_variant="ctrl",
                treatment_variant="trt",
                window_start=now,
                window_end=now - timedelta(minutes=5),
                evaluated_at=now,
                control_sample_count=100,
                treatment_sample_count=100,
            )

    def test_negative_samples_rejected(self) -> None:
        now = _now()
        with pytest.raises(ValidationError):
            NormalizedObservation(
                feature_name="feat",
                experiment_id="exp",
                control_variant="ctrl",
                treatment_variant="trt",
                window_start=now - timedelta(minutes=5),
                window_end=now,
                evaluated_at=now,
                control_sample_count=-1,
                treatment_sample_count=100,
            )

    def test_error_count_exceeding_sample_count_rejected(self) -> None:
        with pytest.raises(ValidationError, match="control_error_count.*cannot exceed"):
            _make_obs(control_sample_count=100, control_error_count=101)

    def test_inconsistent_error_rate_and_count_rejected(self) -> None:
        with pytest.raises(ValidationError, match="Inconsistent control error rate"):
            _make_obs(
                control_sample_count=1000,
                control_error_count=10,  # 1%
                control_error_rate=0.05,  # claimed 5%
            )

    def test_sensitive_patterns_in_identifiers_rejected(self) -> None:
        with pytest.raises(ValidationError, match="sensitive pattern"):
            _make_obs(feature_name="user@example.com")

        with pytest.raises(ValidationError, match="sensitive pattern"):
            _make_obs(experiment_id="https://flagsmith.internal/exp")

        with pytest.raises(ValidationError, match="sensitive pattern"):
            _make_obs(treatment_variant="sk_live_secret123")

    def test_deterministic_window_key(self) -> None:
        obs1 = _make_obs()
        obs2 = NormalizedObservation.model_validate(obs1.model_dump())
        # Same properties produce identical key
        assert obs1.window_key == obs2.window_key
        assert isinstance(obs1.window_key, str)
        assert obs1.feature_name in obs1.window_key


# ── 2. Evidence Quality Assessment Tests ──────────────────────────────────────

class TestEvidenceAssessment:
    """Verification of evidence quality thresholds and failure reasons."""

    def test_sufficient_evidence(self) -> None:
        obs = _make_obs(control_sample_count=500, treatment_sample_count=500)
        policy = EvidencePolicy(min_control_samples=100, min_treatment_samples=100)
        quality, reasons = assess_evidence_quality(obs, policy)
        assert quality == EvidenceQuality.SUFFICIENT
        assert reasons == []

    def test_insufficient_control_samples(self) -> None:
        obs = _make_obs(control_sample_count=50, treatment_sample_count=500)
        policy = EvidencePolicy(min_control_samples=100, min_treatment_samples=100)
        quality, reasons = assess_evidence_quality(obs, policy)
        assert quality == EvidenceQuality.INSUFFICIENT
        assert any("Control sample count (50) is below minimum" in r for r in reasons)

    def test_insufficient_treatment_samples(self) -> None:
        obs = _make_obs(control_sample_count=500, treatment_sample_count=25)
        policy = EvidencePolicy(min_control_samples=100, min_treatment_samples=100)
        quality, reasons = assess_evidence_quality(obs, policy)
        assert quality == EvidenceQuality.INSUFFICIENT
        assert any("Treatment sample count (25) is below minimum" in r for r in reasons)

    def test_short_window_duration(self) -> None:
        obs = _make_obs(window_duration_seconds=30.0)
        policy = EvidencePolicy(min_window_duration_seconds=60.0)
        quality, reasons = assess_evidence_quality(obs, policy)
        assert quality == EvidenceQuality.INSUFFICIENT
        assert any("Window duration" in r and "shorter than minimum" in r for r in reasons)

    def test_stale_metric_data(self) -> None:
        obs = _make_obs(data_freshness_seconds=600.0)  # 10 minutes lag
        policy = EvidencePolicy(max_metric_staleness_seconds=300.0)
        quality, reasons = assess_evidence_quality(obs, policy)
        assert quality == EvidenceQuality.INSUFFICIENT
        assert any("Data freshness lag" in r and "exceeds maximum" in r for r in reasons)

    def test_stale_window_age(self) -> None:
        obs = _make_obs(end_offset_seconds=500.0)  # window ended 500s ago
        policy = EvidencePolicy(max_metric_staleness_seconds=300.0)
        quality, reasons = assess_evidence_quality(obs, policy)
        assert quality == EvidenceQuality.INSUFFICIENT
        assert any("ended 500.0s before evaluation time" in r for r in reasons)

    def test_missing_required_latency_metrics(self) -> None:
        obs = _make_obs(control_p95_latency_ms=None, treatment_p95_latency_ms=None)
        policy = EvidencePolicy(require_latency_metrics=True)
        quality, reasons = assess_evidence_quality(obs, policy)
        assert quality == EvidenceQuality.INSUFFICIENT
        assert any("Missing required control p95 latency" in r for r in reasons)
        assert any("Missing required treatment p95 latency" in r for r in reasons)

    def test_engine_returns_insufficient_evidence_status_and_investigate(self) -> None:
        engine = GuardEngine()
        obs = _make_obs(control_sample_count=10)  # Below min 100
        assessment, state = engine.evaluate(obs)
        assert assessment.status == GuardStatus.INSUFFICIENT_EVIDENCE
        assert assessment.evidence_quality == EvidenceQuality.INSUFFICIENT
        assert assessment.recommendation == Recommendation.INVESTIGATE
        assert state.current_status == GuardStatus.INSUFFICIENT_EVIDENCE
        assert state.last_recommendation == Recommendation.INVESTIGATE
        assert state.consecutive_breaches == 0


# ── 3. Error Rate Policy Tests ────────────────────────────────────────────────

class TestErrorRatePolicy:
    """Verification of error rate risk evaluation and edge cases."""

    def test_healthy_error_rates(self) -> None:
        policy = ErrorRatePolicy()
        obs = _make_obs(control_error_rate=0.02, treatment_error_rate=0.019)
        evaluation = evaluate_error_rate(obs, policy)
        assert evaluation.severity == RiskSeverity.NONE
        assert evaluation.triggered_rules == []
        assert evaluation.relative_difference is not None
        assert evaluation.relative_difference < 0

    def test_relative_warning_degradation(self) -> None:
        # Control 2.0%, treatment 2.6% -> +30% relative increase (warning threshold is 20%)
        policy = ErrorRatePolicy(relative_warning_threshold=0.20, relative_critical_threshold=0.50)
        obs = _make_obs(control_error_rate=0.02, treatment_error_rate=0.026)
        evaluation = evaluate_error_rate(obs, policy)
        assert evaluation.severity == RiskSeverity.AT_RISK
        assert len(evaluation.triggered_rules) == 1
        assert evaluation.triggered_rules[0].rule_id == "ERR_REL_WARNING"
        assert evaluation.triggered_rules[0].severity == RiskSeverity.AT_RISK

    def test_relative_critical_degradation(self) -> None:
        # Control 2.0%, treatment 3.4% -> +70% relative increase (critical threshold is 50%)
        policy = ErrorRatePolicy(relative_warning_threshold=0.20, relative_critical_threshold=0.50)
        obs = _make_obs(control_error_rate=0.02, treatment_error_rate=0.034)
        evaluation = evaluate_error_rate(obs, policy)
        assert evaluation.severity == RiskSeverity.CRITICAL
        assert any(r.rule_id == "ERR_REL_CRITICAL" for r in evaluation.triggered_rules)

    def test_absolute_critical_degradation(self) -> None:
        # Control 1.0%, treatment 7.0% -> +6.0 percentage points absolute (critical is +5.0%)
        policy = ErrorRatePolicy(absolute_critical_threshold=0.05)
        obs = _make_obs(control_error_rate=0.01, treatment_error_rate=0.07)
        evaluation = evaluate_error_rate(obs, policy)
        assert evaluation.severity == RiskSeverity.CRITICAL
        assert any(r.rule_id == "ERR_ABS_CRITICAL" for r in evaluation.triggered_rules)

    def test_max_treatment_error_rate_hard_cap(self) -> None:
        # Treatment has 12% error rate, exceeding 10% hard cap
        policy = ErrorRatePolicy(max_treatment_error_rate=0.10)
        obs = _make_obs(control_error_rate=0.11, treatment_error_rate=0.12)
        evaluation = evaluate_error_rate(obs, policy)
        assert evaluation.severity == RiskSeverity.CRITICAL
        assert any(r.rule_id == "ERR_MAX_TREATMENT_CRITICAL" for r in evaluation.triggered_rules)

    def test_zero_control_error_rate_safe_handling(self) -> None:
        policy = ErrorRatePolicy(
            zero_control_absolute_threshold=0.01,
            absolute_warning_threshold=0.02,
            absolute_critical_threshold=0.05,
        )
        # 1. Tiny fluctuation (0.2%) when control is 0.0% -> within noise threshold, healthy
        obs_tiny = _make_obs(control_error_rate=0.0, treatment_error_rate=0.002)
        eval_tiny = evaluate_error_rate(obs_tiny, policy)
        assert eval_tiny.severity == RiskSeverity.NONE

        # 2. Meaningful increase (1.5%) -> warning
        obs_warn = _make_obs(control_error_rate=0.0, treatment_error_rate=0.015)
        eval_warn = evaluate_error_rate(obs_warn, policy)
        assert eval_warn.severity == RiskSeverity.AT_RISK
        assert any(r.rule_id == "ERR_ZERO_CTRL_WARNING" for r in eval_warn.triggered_rules)

        # 3. Large increase (6.0%) -> critical
        obs_crit = _make_obs(control_error_rate=0.0, treatment_error_rate=0.06)
        eval_crit = evaluate_error_rate(obs_crit, policy)
        assert eval_crit.severity == RiskSeverity.CRITICAL
        assert any(r.rule_id == "ERR_ZERO_CTRL_CRITICAL" for r in eval_crit.triggered_rules)


# ── 4. Latency Policy Tests ───────────────────────────────────────────────────

class TestLatencyPolicy:
    """Verification of p95 latency risk evaluation and edge cases."""

    def test_healthy_latency(self) -> None:
        policy = LatencyPolicy()
        obs = _make_obs(control_p95_latency_ms=200.0, treatment_p95_latency_ms=190.0)
        evaluation = evaluate_latency_p95(obs, policy)
        assert evaluation is not None
        assert evaluation.severity == RiskSeverity.NONE
        assert evaluation.triggered_rules == []

    def test_warning_latency_degradation(self) -> None:
        # Control 200ms, treatment 260ms -> +30% relative increase (warning is 25%)
        policy = LatencyPolicy(relative_warning_threshold=0.25, relative_critical_threshold=0.50)
        obs = _make_obs(control_p95_latency_ms=200.0, treatment_p95_latency_ms=260.0)
        evaluation = evaluate_latency_p95(obs, policy)
        assert evaluation is not None
        assert evaluation.severity == RiskSeverity.AT_RISK
        assert any(r.rule_id == "LAT_REL_WARNING" for r in evaluation.triggered_rules)

    def test_critical_latency_degradation(self) -> None:
        # Control 200ms, treatment 320ms -> +60% relative increase (critical is 50%)
        policy = LatencyPolicy(relative_warning_threshold=0.25, relative_critical_threshold=0.50)
        obs = _make_obs(control_p95_latency_ms=200.0, treatment_p95_latency_ms=320.0)
        evaluation = evaluate_latency_p95(obs, policy)
        assert evaluation is not None
        assert evaluation.severity == RiskSeverity.CRITICAL
        assert any(r.rule_id == "LAT_REL_CRITICAL" for r in evaluation.triggered_rules)

    def test_absolute_critical_latency_increase(self) -> None:
        # Control 1000ms, treatment 1350ms (+350ms increase, critical is 300ms)
        policy = LatencyPolicy(absolute_critical_increase_ms=300.0)
        obs = _make_obs(control_p95_latency_ms=1000.0, treatment_p95_latency_ms=1350.0)
        evaluation = evaluate_latency_p95(obs, policy)
        assert evaluation is not None
        assert evaluation.severity == RiskSeverity.CRITICAL
        assert any(r.rule_id == "LAT_ABS_CRITICAL" for r in evaluation.triggered_rules)

    def test_max_treatment_p95_hard_cap(self) -> None:
        # Treatment has 2500ms p95 latency, exceeding 2000ms hard cap
        policy = LatencyPolicy(max_treatment_p95_ms=2000.0)
        obs = _make_obs(control_p95_latency_ms=2400.0, treatment_p95_latency_ms=2500.0)
        evaluation = evaluate_latency_p95(obs, policy)
        assert evaluation is not None
        assert evaluation.severity == RiskSeverity.CRITICAL
        assert any(r.rule_id == "LAT_MAX_TREATMENT_CRITICAL" for r in evaluation.triggered_rules)

    def test_small_baseline_latency_fluctuation_ignored(self) -> None:
        # Control 5ms, treatment 8ms (+60% increase, but both < 20ms baseline floor and +3ms < 100ms absolute)
        policy = LatencyPolicy(
            min_control_latency_ms_for_relative=20.0,
            absolute_warning_increase_ms=100.0,
        )
        obs = _make_obs(control_p95_latency_ms=5.0, treatment_p95_latency_ms=8.0)
        evaluation = evaluate_latency_p95(obs, policy)
        assert evaluation is not None
        assert evaluation.severity == RiskSeverity.NONE


# ── 5. Combined Multi-Signal Risk Tests ───────────────────────────────────────

class TestCombinedRiskAggregation:
    """Critical signals must not be masked by healthy metrics."""

    def test_critical_error_with_healthy_latency_is_critical(self) -> None:
        engine = GuardEngine(
            GuardPolicy(
                consecutive_breaches_required=1,
                error_rate=ErrorRatePolicy(absolute_critical_threshold=0.05),
                latency=LatencyPolicy(relative_critical_threshold=0.50),
            )
        )
        # Error rate is critical (+6%), latency is healthy (identical 150ms)
        obs = _make_obs(
            control_error_rate=0.01,
            treatment_error_rate=0.07,
            control_p95_latency_ms=150.0,
            treatment_p95_latency_ms=150.0,
        )
        assessment, _ = engine.evaluate(obs)
        assert assessment.status == GuardStatus.CRITICAL
        assert assessment.recommendation == Recommendation.ROLLBACK_RECOMMENDED
        assert any(r.rule_id == "ERR_ABS_CRITICAL" for r in assessment.triggered_rules)

    def test_critical_latency_with_healthy_error_rate_is_critical(self) -> None:
        engine = GuardEngine(
            GuardPolicy(
                consecutive_breaches_required=1,
                latency=LatencyPolicy(absolute_critical_increase_ms=300.0),
            )
        )
        # Error rate is healthy (both 1%), latency is critical (+400ms)
        obs = _make_obs(
            control_error_rate=0.01,
            treatment_error_rate=0.01,
            control_p95_latency_ms=100.0,
            treatment_p95_latency_ms=500.0,
        )
        assessment, _ = engine.evaluate(obs)
        assert assessment.status == GuardStatus.CRITICAL
        assert assessment.recommendation == Recommendation.ROLLBACK_RECOMMENDED
        assert any(r.rule_id == "LAT_ABS_CRITICAL" for r in assessment.triggered_rules)


# ── 6. State Management, Consecutive Breaches, Recovery & Cooldown ───────────

class TestStateManagementAndTransitions:
    """Stateful consecutive breach tracking, recovery hysteresis, deduplication and cooldown."""

    def test_consecutive_breaches_required_delays_critical_action(self) -> None:
        # Requires 2 consecutive breaches before recommending ROLLBACK_RECOMMENDED
        engine = GuardEngine(
            GuardPolicy(
                consecutive_breaches_required=2,
                error_rate=ErrorRatePolicy(absolute_critical_threshold=0.05),
            )
        )
        state = GuardState.initialize("feat", "exp")

        # Window 1: 1st critical breach (+6%)
        obs1 = _make_obs(
            feature_name="feat",
            experiment_id="exp",
            control_error_rate=0.01,
            treatment_error_rate=0.07,
            end_offset_seconds=300.0,
        )
        ass1, state1 = engine.evaluate(obs1, state)
        # 1st breach classified as AT_RISK and INVESTIGATE
        assert ass1.status == GuardStatus.AT_RISK
        assert ass1.recommendation == Recommendation.INVESTIGATE
        assert state1.consecutive_breaches == 1

        # Window 2: 2nd consecutive critical breach (+6%)
        obs2 = _make_obs(
            feature_name="feat",
            experiment_id="exp",
            control_error_rate=0.01,
            treatment_error_rate=0.07,
            end_offset_seconds=10.0,
        )
        ass2, state2 = engine.evaluate(obs2, state1)
        # 2nd breach triggers CRITICAL and ROLLBACK_RECOMMENDED
        assert ass2.status == GuardStatus.CRITICAL
        assert ass2.recommendation == Recommendation.ROLLBACK_RECOMMENDED
        assert state2.consecutive_breaches == 2

    def test_duplicate_window_does_not_increment_counters(self) -> None:
        engine = GuardEngine(
            GuardPolicy(
                consecutive_breaches_required=2,
                error_rate=ErrorRatePolicy(absolute_critical_threshold=0.05),
            )
        )
        obs = _make_obs(control_error_rate=0.01, treatment_error_rate=0.07)

        # First evaluation
        ass1, state1 = engine.evaluate(obs)
        assert state1.consecutive_breaches == 1
        assert ass1.is_duplicate_window is False

        # Evaluating the exact same observation window again
        ass2, state2 = engine.evaluate(obs, state1)
        assert ass2.is_duplicate_window is True
        # Counter must NOT increment to 2!
        assert state2.consecutive_breaches == 1
        assert "Duplicate observation window" in ass2.reasons[0]

    def test_recovery_hysteresis_requires_consecutive_healthy_windows(self) -> None:
        # Requires 2 consecutive healthy windows to transition back to HEALTHY
        engine = GuardEngine(
            GuardPolicy(
                consecutive_breaches_required=1,
                consecutive_recoveries_required=2,
                error_rate=ErrorRatePolicy(absolute_warning_threshold=0.02),
            )
        )
        state = GuardState.initialize("feat", "exp")

        # 1. Breach window (warning level: 1.0% -> 1.3%, which is +30% relative, above warning 20%)
        obs_bad = _make_obs(control_error_rate=0.01, treatment_error_rate=0.013, end_offset_seconds=200.0)
        ass_bad, state_bad = engine.evaluate(obs_bad, state)
        assert ass_bad.status == GuardStatus.AT_RISK
        assert state_bad.consecutive_breaches == 1

        # 2. Window 1 recovers (healthy)
        obs_rec1 = _make_obs(control_error_rate=0.01, treatment_error_rate=0.01, end_offset_seconds=100.0)
        ass_rec1, state_rec1 = engine.evaluate(obs_rec1, state_bad)
        # Still AT_RISK pending 2nd consecutive recovery window
        assert ass_rec1.status == GuardStatus.AT_RISK
        assert state_rec1.consecutive_recoveries == 1
        assert any("Recovering: 1/2" in r for r in ass_rec1.reasons)

        # 3. Window 2 recovers (healthy)
        obs_rec2 = _make_obs(control_error_rate=0.01, treatment_error_rate=0.01, end_offset_seconds=10.0)
        ass_rec2, state_rec2 = engine.evaluate(obs_rec2, state_rec1)
        # Fully recovered!
        assert ass_rec2.status == GuardStatus.HEALTHY
        assert ass_rec2.recommendation == Recommendation.CONTINUE
        assert state_rec2.consecutive_recoveries == 2

    def test_recommendation_cooldown(self) -> None:
        engine = GuardEngine(
            GuardPolicy(
                consecutive_breaches_required=1,
                cooldown_seconds=300.0,
                error_rate=ErrorRatePolicy(absolute_critical_threshold=0.05),
            )
        )
        # 1. First critical assessment triggers ROLLBACK_RECOMMENDED
        obs1 = _make_obs(control_error_rate=0.01, treatment_error_rate=0.08, end_offset_seconds=100.0)
        ass1, state1 = engine.evaluate(obs1)
        assert ass1.recommendation == Recommendation.ROLLBACK_RECOMMENDED
        assert state1.last_recommendation_time is not None

        # 2. Next critical assessment 60 seconds later (within 300s cooldown)
        now2 = obs1.evaluated_at + timedelta(seconds=60)
        obs2 = NormalizedObservation(
            feature_name="checkout_flow",
            experiment_id="exp_v2",
            control_variant="control",
            treatment_variant="treatment_a",
            window_start=obs1.window_start + timedelta(seconds=60),
            window_end=obs1.window_end + timedelta(seconds=60),
            evaluated_at=now2,
            control_sample_count=1000,
            treatment_sample_count=1000,
            control_error_rate=0.01,
            treatment_error_rate=0.08,
        )
        ass2, state2 = engine.evaluate(obs2, state1)
        assert ass2.status == GuardStatus.CRITICAL
        # Explains recommendation is in cooldown
        assert any("in cooldown" in r for r in ass2.reasons)
        # Cooldown timer not reset prematurely
        assert state2.last_recommendation_time == state1.last_recommendation_time

    def test_independent_experiments_do_not_share_state(self) -> None:
        engine = GuardEngine(GuardPolicy(consecutive_breaches_required=1))

        obs_exp1 = _make_obs(experiment_id="exp_1", control_error_rate=0.01, treatment_error_rate=0.10)
        ass_exp1, state_exp1 = engine.evaluate(obs_exp1)
        assert ass_exp1.status == GuardStatus.CRITICAL

        # Experiment 2 is completely healthy
        obs_exp2 = _make_obs(experiment_id="exp_2", control_error_rate=0.01, treatment_error_rate=0.01)
        ass_exp2, state_exp2 = engine.evaluate(obs_exp2)
        assert ass_exp2.status == GuardStatus.HEALTHY
        assert state_exp2.consecutive_breaches == 0


# ── 7. Security, Determinism & Serialization Tests ────────────────────────────

class TestSecurityAndDeterminism:
    """Determinism, clean serialization, and zero PII."""

    def test_deterministic_output_for_identical_inputs(self) -> None:
        engine = GuardEngine()
        obs = _make_obs(control_error_rate=0.01, treatment_error_rate=0.02)

        ass1, st1 = engine.evaluate(obs)
        ass2, st2 = engine.evaluate(obs)

        assert ass1.status == ass2.status
        assert ass1.recommendation == ass2.recommendation
        assert ass1.reasons == ass2.reasons
        assert st1.to_dict() == st2.to_dict()

    def test_state_serialization_round_trip(self) -> None:
        st = GuardState(
            feature_name="search_v2",
            experiment_id="exp_99",
            last_window_key="key_123",
            last_evaluated_at=_now(),
            consecutive_breaches=2,
            consecutive_recoveries=0,
            current_status=GuardStatus.AT_RISK,
            last_recommendation=Recommendation.PAUSE_ROLLOUT,
            last_recommendation_time=_now(),
        )
        d = st.to_dict()
        restored = GuardState.from_dict(d)
        assert restored == st

    def test_assessment_json_serialization(self) -> None:
        engine = GuardEngine()
        obs = _make_obs()
        ass, _ = engine.evaluate(obs)
        json_data = ass.model_dump(mode="json")
        assert json_data["status"] == "HEALTHY"
        assert json_data["recommendation"] == "CONTINUE"
        assert isinstance(json_data["assessment_id"], str)

    def test_assessment_contains_zero_pii(self) -> None:
        engine = GuardEngine()
        obs = _make_obs(
            feature_name="checkout_v2",
            experiment_id="exp_10",
            control_error_rate=0.01,
            treatment_error_rate=0.05,
        )
        ass, _ = engine.evaluate(obs)
        raw_repr = str(ass.model_dump())
        assert "@" not in raw_repr
        assert "sk_" not in raw_repr
        assert "http://" not in raw_repr
        assert "https://" not in raw_repr
