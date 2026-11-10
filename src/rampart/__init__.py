"""RAMPART — Risk-Aware Monitoring and Protection for Adaptive Rollouts and Treatments.

Instrumentation prototype:
- Component 1: EvaluationSnapshot, four-state classification, SDK wrapper.
- Component 2 (Stage 1): FastAPI/Starlette ASGI middleware foundation.
- Component 2 (Stage 2): Prometheus metrics integration.
- Component 3: Guard Risk Assessment Engine.
- Component 4: Gate Pre-Rollout Validation Engine.
- Component 5: Chronicle Evidence Store and Incident Timeline.

SDK dependency (pinned): flagsmith==6.5.0, flagsmith-flag-engine==11.1.2
See research/rampart_sdk_version_verification.md for verification evidence.
"""

from rampart.chronicle import (
    ChronicleConflictError,
    ChronicleError,
    ChronicleEvent,
    ChronicleIntegrityError,
    ChronicleRepository,
    ChronicleSecurityError,
    ChronicleService,
    ChronicleStorageError,
    ChronicleValidationError,
    EventType,
    EvidenceKind,
    GateEvidenceSnapshot,
    GuardEvidenceSnapshot,
    IntegrityVerifier,
    MetricObservationSnapshot,
    StreamIntegrityResult,
    init_db,
)
from rampart.exceptions import (
    RampartError,
    RampartEvaluationError,
    RampartFeatureNotFoundError,
    SanitizedSDKError,
)
from rampart.gate import (
    ConfigValidationResult,
    GateAssessment,
    GateEngine,
    GateStatus,
    MetricReadiness,
    MonitoringReadinessResult,
    ReadinessStatus,
    RolloutConfig,
    ScenarioId,
    ScenarioResult,
    ValidationIssue,
    VariantAllocation,
    execute_all_scenarios,
    run_scenario,
    validate_configuration,
    validate_monitoring_readiness,
)
from rampart.guard import (
    ErrorRatePolicy,
    EvidencePolicy,
    EvidenceQuality,
    GuardAssessment,
    GuardEngine,
    GuardPolicy,
    GuardState,
    GuardStatus,
    LatencyPolicy,
    MetricEvaluation,
    NormalizedObservation,
    Recommendation,
    RiskSeverity,
    TriggeredRule,
    assess_evidence_quality,
    evaluate_error_rate,
    evaluate_latency_p95,
)
from rampart.metrics import (
    CONTENT_TYPE_LATEST,
    OUTCOME_HTTP_ERROR,
    OUTCOME_HTTP_SUCCESS,
    RampartMetrics,
    RampartMetricsConfig,
    classify_http_outcome,
)
from rampart.middleware import (
    RampartMiddleware,
    clean_evaluation_context,
    default_error_response,
    get_request_evaluations,
)
from rampart.snapshot import (
    EvaluationSnapshot,
    VariantState,
    classify_flag,
)
from rampart.wrapper import (
    EvaluationCollector,
    clear_evaluations,
    evaluate,
    get_current_collector,
    get_current_evaluations,
)

__version__ = "0.1.0"

__all__ = [
    "CONTENT_TYPE_LATEST",
    "ChronicleConflictError",
    "ChronicleError",
    "ChronicleEvent",
    "ChronicleIntegrityError",
    "ChronicleRepository",
    "ChronicleSecurityError",
    "ChronicleService",
    "ChronicleStorageError",
    "ChronicleValidationError",
    "ConfigValidationResult",
    "ErrorRatePolicy",
    "EvaluationCollector",
    "EvaluationSnapshot",
    "EvidencePolicy",
    "EvidenceQuality",
    "EventType",
    "EvidenceKind",
    "GateAssessment",
    "GateEngine",
    "GateEvidenceSnapshot",
    "GateStatus",
    "GuardAssessment",
    "GuardEngine",
    "GuardEvidenceSnapshot",
    "GuardPolicy",
    "GuardState",
    "GuardStatus",
    "IntegrityVerifier",
    "LatencyPolicy",
    "MetricEvaluation",
    "MetricObservationSnapshot",
    "MetricReadiness",
    "MonitoringReadinessResult",
    "NormalizedObservation",
    "OUTCOME_HTTP_ERROR",
    "OUTCOME_HTTP_SUCCESS",
    "RampartError",
    "RampartEvaluationError",
    "RampartFeatureNotFoundError",
    "RampartMetrics",
    "RampartMetricsConfig",
    "RampartMiddleware",
    "ReadinessStatus",
    "Recommendation",
    "RiskSeverity",
    "RolloutConfig",
    "SanitizedSDKError",
    "ScenarioId",
    "ScenarioResult",
    "StreamIntegrityResult",
    "TriggeredRule",
    "ValidationIssue",
    "VariantAllocation",
    "VariantState",
    "assess_evidence_quality",
    "classify_flag",
    "classify_http_outcome",
    "clean_evaluation_context",
    "clear_evaluations",
    "default_error_response",
    "evaluate",
    "evaluate_error_rate",
    "evaluate_latency_p95",
    "execute_all_scenarios",
    "get_current_collector",
    "get_current_evaluations",
    "get_request_evaluations",
    "init_db",
    "run_scenario",
    "validate_configuration",
    "validate_monitoring_readiness",
]
