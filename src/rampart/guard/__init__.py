"""RAMPART Guard Risk Assessment Engine (Component 3).

Deterministic policy evaluation engine providing:
- Normalized observation models.
- Evidence quality assessment.
- Error-rate and latency p95 degradation evaluation.
- Stateful consecutive breach and recovery tracking.
- Cooldown and duplicate window deduplication.
- Structured, explainable risk assessments.
"""

from rampart.guard.engine import GuardEngine
from rampart.guard.evidence import assess_evidence_quality
from rampart.guard.evaluator import evaluate_error_rate, evaluate_latency_p95
from rampart.guard.models import (
    EvidenceQuality,
    GuardAssessment,
    GuardStatus,
    MetricEvaluation,
    NormalizedObservation,
    Recommendation,
    RiskSeverity,
    TriggeredRule,
)
from rampart.guard.policy import (
    ErrorRatePolicy,
    EvidencePolicy,
    GuardPolicy,
    LatencyPolicy,
)
from rampart.guard.state import GuardState

__all__ = [
    "ErrorRatePolicy",
    "EvidencePolicy",
    "EvidenceQuality",
    "GuardAssessment",
    "GuardEngine",
    "GuardPolicy",
    "GuardState",
    "GuardStatus",
    "LatencyPolicy",
    "MetricEvaluation",
    "NormalizedObservation",
    "Recommendation",
    "RiskSeverity",
    "TriggeredRule",
    "assess_evidence_quality",
    "evaluate_error_rate",
    "evaluate_latency_p95",
]

