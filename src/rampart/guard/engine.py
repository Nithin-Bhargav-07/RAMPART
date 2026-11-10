"""Guard Risk Assessment Engine core.

Pure, deterministic evaluation orchestrator consuming normalized observations
and state, checking evidence quality, evaluating metric risk, managing consecutive
breaches and hysteresis, and producing structured explainable assessments.
"""

from __future__ import annotations

from uuid import uuid4

from rampart.guard.evidence import assess_evidence_quality
from rampart.guard.evaluator import evaluate_error_rate, evaluate_latency_p95
from rampart.guard.models import (
    EvidenceQuality,
    GuardAssessment,
    GuardStatus,
    NormalizedObservation,
    Recommendation,
    RiskSeverity,
)
from rampart.guard.policy import GuardPolicy
from rampart.guard.state import GuardState


class GuardEngine:
    """RAMPART Guard Risk Assessment Engine.

    Evaluates experiment and rollout risk deterministically.
    """

    def __init__(self, policy: GuardPolicy | None = None) -> None:
        self.policy = policy or GuardPolicy()

    def evaluate(
        self,
        observation: NormalizedObservation,
        state: GuardState | None = None,
    ) -> tuple[GuardAssessment, GuardState]:
        """Evaluate a normalized observation against policy and state.

        Parameters
        ----------
        observation:
            Normalized observation for the window.
        state:
            Previous state for this experiment. If None, initialized cleanly.

        Returns
        -------
        tuple[GuardAssessment, GuardState]
            Deterministic assessment and updated state.
        """
        current_state = state or GuardState.initialize(
            feature_name=observation.feature_name,
            experiment_id=observation.experiment_id,
        )

        window_key = observation.window_key
        sample_counts = {
            "control": observation.control_sample_count,
            "treatment": observation.treatment_sample_count,
        }

        # 1. Duplicate window check
        if current_state.last_window_key == window_key:
            assessment = GuardAssessment(
                assessment_id=str(uuid4()),
                feature_name=observation.feature_name,
                experiment_id=observation.experiment_id,
                control_variant=observation.control_variant,
                treatment_variant=observation.treatment_variant,
                evaluated_at=observation.evaluated_at,
                window_start=observation.window_start,
                window_end=observation.window_end,
                status=current_state.current_status,
                evidence_quality=EvidenceQuality.SUFFICIENT,
                recommendation=current_state.last_recommendation,
                reasons=[
                    f"Duplicate observation window ({window_key}) previously evaluated. "
                    "State and consecutive counters preserved without double-counting."
                ],
                policy_version=self.policy.policy_version,
                sample_counts=sample_counts,
                consecutive_breaches=current_state.consecutive_breaches,
                consecutive_recoveries=current_state.consecutive_recoveries,
                is_duplicate_window=True,
            )
            return assessment, current_state

        # 2. Evidence quality assessment
        evidence_quality, evidence_reasons = assess_evidence_quality(
            observation, self.policy.evidence
        )

        if evidence_quality == EvidenceQuality.INSUFFICIENT:
            status = GuardStatus.INSUFFICIENT_EVIDENCE
            recommendation = Recommendation.INVESTIGATE
            reasons = [
                "Evidence quality is insufficient to evaluate risk reliably:"
            ] + evidence_reasons

            updated_state = current_state.model_copy(
                update={
                    "last_window_key": window_key,
                    "last_evaluated_at": observation.evaluated_at,
                    "current_status": status,
                    "last_recommendation": recommendation,
                }
            )

            assessment = GuardAssessment(
                assessment_id=str(uuid4()),
                feature_name=observation.feature_name,
                experiment_id=observation.experiment_id,
                control_variant=observation.control_variant,
                treatment_variant=observation.treatment_variant,
                evaluated_at=observation.evaluated_at,
                window_start=observation.window_start,
                window_end=observation.window_end,
                status=status,
                evidence_quality=EvidenceQuality.INSUFFICIENT,
                recommendation=recommendation,
                reasons=reasons,
                policy_version=self.policy.policy_version,
                sample_counts=sample_counts,
                consecutive_breaches=current_state.consecutive_breaches,
                consecutive_recoveries=current_state.consecutive_recoveries,
                is_duplicate_window=False,
            )
            return assessment, updated_state

        # 3. Metric risk evaluations
        err_eval = evaluate_error_rate(observation, self.policy.error_rate)
        lat_eval = evaluate_latency_p95(observation, self.policy.latency)

        metric_evaluations = [err_eval]
        if lat_eval is not None:
            metric_evaluations.append(lat_eval)

        triggered_rules = [r for m in metric_evaluations for r in m.triggered_rules]

        # Aggregate raw severity across metrics: CRITICAL cannot be masked by healthy metrics
        if any(m.severity == RiskSeverity.CRITICAL for m in metric_evaluations):
            raw_severity = RiskSeverity.CRITICAL
        elif any(m.severity == RiskSeverity.AT_RISK for m in metric_evaluations):
            raw_severity = RiskSeverity.AT_RISK
        else:
            raw_severity = RiskSeverity.NONE

        # 4. Stateful breach and recovery tracking
        is_breached = raw_severity in (RiskSeverity.CRITICAL, RiskSeverity.AT_RISK)
        if is_breached:
            consecutive_breaches = current_state.consecutive_breaches + 1
            consecutive_recoveries = 0
        else:
            consecutive_recoveries = current_state.consecutive_recoveries + 1
            consecutive_breaches = 0

        # 5. Status determination with consecutive breach requirements & hysteresis
        reasons: list[str] = []

        if is_breached:
            for rule in triggered_rules:
                reasons.append(f"[{rule.rule_id}] {rule.message}")

            if raw_severity == RiskSeverity.CRITICAL:
                if consecutive_breaches >= self.policy.consecutive_breaches_required:
                    status = GuardStatus.CRITICAL
                    reasons.append(
                        f"Critical degradation sustained for {consecutive_breaches} consecutive window(s) "
                        f"(threshold: {self.policy.consecutive_breaches_required})."
                    )
                else:
                    status = GuardStatus.AT_RISK
                    reasons.append(
                        f"Critical degradation detected in window ({consecutive_breaches}/"
                        f"{self.policy.consecutive_breaches_required} required consecutive breaches); "
                        "classified as AT_RISK pending sustained breach."
                    )
            else:
                status = GuardStatus.AT_RISK
                reasons.append(
                    f"Risk degradation detected for {consecutive_breaches} consecutive window(s)."
                )
        else:
            # Healthy window
            if current_state.current_status in (GuardStatus.CRITICAL, GuardStatus.AT_RISK):
                if consecutive_recoveries >= self.policy.consecutive_recoveries_required:
                    status = GuardStatus.HEALTHY
                    reasons.append(
                        f"Rollout recovered: {consecutive_recoveries} consecutive healthy window(s) observed "
                        f"(recovery threshold: {self.policy.consecutive_recoveries_required})."
                    )
                else:
                    status = GuardStatus.AT_RISK
                    reasons.append(
                        f"Recovering: {consecutive_recoveries}/{self.policy.consecutive_recoveries_required} "
                        "consecutive healthy window(s) observed; maintaining AT_RISK until sustained recovery."
                    )
            else:
                status = GuardStatus.HEALTHY
                reasons.append("All observed metrics within acceptable operating thresholds.")

        # 6. Recommendation and Cooldown
        if status == GuardStatus.CRITICAL:
            candidate_recommendation = Recommendation.ROLLBACK_RECOMMENDED
        elif status == GuardStatus.AT_RISK:
            if consecutive_breaches >= self.policy.consecutive_breaches_required:
                candidate_recommendation = Recommendation.PAUSE_ROLLOUT
            else:
                candidate_recommendation = Recommendation.INVESTIGATE
        else:
            candidate_recommendation = Recommendation.CONTINUE

        final_recommendation = candidate_recommendation
        rec_time = current_state.last_recommendation_time

        # Cooldown management for actionable recommendations
        if candidate_recommendation in (
            Recommendation.ROLLBACK_RECOMMENDED,
            Recommendation.PAUSE_ROLLOUT,
        ):
            if (
                current_state.last_recommendation == candidate_recommendation
                and current_state.last_recommendation_time is not None
            ):
                elapsed = (
                    observation.evaluated_at - current_state.last_recommendation_time
                ).total_seconds()
                if elapsed < self.policy.cooldown_seconds:
                    reasons.append(
                        f"Recommendation {candidate_recommendation.value} in cooldown "
                        f"({elapsed:.1f}s elapsed < {self.policy.cooldown_seconds:.1f}s cooldown)."
                    )
                else:
                    rec_time = observation.evaluated_at
            else:
                rec_time = observation.evaluated_at
        else:
            rec_time = None

        updated_state = current_state.model_copy(
            update={
                "last_window_key": window_key,
                "last_evaluated_at": observation.evaluated_at,
                "consecutive_breaches": consecutive_breaches,
                "consecutive_recoveries": consecutive_recoveries,
                "current_status": status,
                "last_recommendation": final_recommendation,
                "last_recommendation_time": rec_time,
            }
        )

        assessment = GuardAssessment(
            assessment_id=str(uuid4()),
            feature_name=observation.feature_name,
            experiment_id=observation.experiment_id,
            control_variant=observation.control_variant,
            treatment_variant=observation.treatment_variant,
            evaluated_at=observation.evaluated_at,
            window_start=observation.window_start,
            window_end=observation.window_end,
            status=status,
            evidence_quality=EvidenceQuality.SUFFICIENT,
            recommendation=final_recommendation,
            metric_evaluations=metric_evaluations,
            triggered_rules=triggered_rules,
            reasons=reasons,
            policy_version=self.policy.policy_version,
            sample_counts=sample_counts,
            consecutive_breaches=consecutive_breaches,
            consecutive_recoveries=consecutive_recoveries,
            is_duplicate_window=False,
        )

        return assessment, updated_state

