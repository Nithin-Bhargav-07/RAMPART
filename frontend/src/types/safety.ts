/**
 * Typed mirrors of the backend Gate, Guard and Chronicle response models.
 *
 * These types intentionally describe only fields the backend actually returns.
 * Never add optimistic or fabricated defaults here: absent backend values must
 * remain absent so the UI can distinguish "not evaluated" from "healthy".
 */

// ── Gate ────────────────────────────────────────────────────────────────────

export type GateStatus = 'READY' | 'WARNING' | 'BLOCKED';

export type ReadinessStatus = 'AVAILABLE' | 'MISSING' | 'STALE' | 'UNVERIFIED';

export type GateScenarioId =
  | 'NORMAL_ROLLOUT'
  | 'ERROR_RATE_DEGRADATION'
  | 'LATENCY_DEGRADATION'
  | 'INSUFFICIENT_TRAFFIC'
  | 'STALE_METRICS'
  | 'MISSING_MONITORING';

export interface ValidationIssue {
  field: string;
  issue_type: 'ERROR' | 'WARNING';
  message: string;
}

export interface ConfigValidationResult {
  is_valid: boolean;
  errors: ValidationIssue[];
  warnings: ValidationIssue[];
}

export interface MetricReadiness {
  metric_name: string;
  status: ReadinessStatus;
  distinguishes_variants: boolean;
  details: string;
}

export interface MonitoringReadinessResult {
  overall_status: ReadinessStatus;
  metrics: MetricReadiness[];
  missing_metrics: string[];
  warnings: string[];
}

export interface GateScenarioResult {
  scenario_id: GateScenarioId;
  description: string;
  simulated_characteristics: Record<string, unknown>;
  expected_guard_status: string;
  actual_guard_status: string;
  passed: boolean;
  explanation: string;
}

export interface GateAssessment {
  assessment_id: string;
  feature_name: string;
  experiment_id: string;
  environment: string;
  config_fingerprint: string;
  evaluated_at: string;
  status: GateStatus;
  overall_status: GateStatus;
  can_proceed: boolean;
  config_validation: ConfigValidationResult;
  monitoring_readiness: MonitoringReadinessResult;
  scenario_results: GateScenarioResult[];
  warnings: string[];
  blocking_reasons: string[];
  guard_policy_version: string;
  explanation: string;
}

// ── Guard ───────────────────────────────────────────────────────────────────

export type GuardStatus =
  | 'HEALTHY'
  | 'AT_RISK'
  | 'CRITICAL'
  | 'INSUFFICIENT_EVIDENCE';

export type EvidenceQuality = 'SUFFICIENT' | 'INSUFFICIENT';

export type GuardRecommendation =
  | 'CONTINUE'
  | 'INVESTIGATE'
  | 'PAUSE_ROLLOUT'
  | 'ROLLBACK_RECOMMENDED';

export type RiskSeverity = 'NONE' | 'AT_RISK' | 'CRITICAL';

export interface TriggeredRule {
  rule_id: string;
  metric_name: string;
  severity: RiskSeverity;
  observed_value: number;
  threshold: number;
  message: string;
}

export interface MetricEvaluation {
  metric_name: string;
  severity: RiskSeverity;
  control_value: number | null;
  treatment_value: number | null;
  absolute_difference: number | null;
  relative_difference: number | null;
  triggered_rules: TriggeredRule[];
}

export interface GuardAssessment {
  assessment_id: string;
  feature_name: string;
  experiment_id: string;
  control_variant: string;
  treatment_variant: string;
  evaluated_at: string;
  window_start: string;
  window_end: string;
  status: GuardStatus;
  overall_status: GuardStatus;
  evidence_quality: EvidenceQuality;
  recommendation: GuardRecommendation;
  metric_evaluations: MetricEvaluation[];
  triggered_rules: TriggeredRule[];
  reasons: string[];
  policy_version: string;
  sample_counts: Record<string, number>;
  consecutive_breaches: number;
  consecutive_recoveries: number;
  is_duplicate_window: boolean;
}

/** Persisted Guard hysteresis state returned by POST /guard/evaluate. */
export interface GuardState {
  feature_name: string;
  experiment_id: string;
  last_window_key: string | null;
  last_evaluated_at: string | null;
  consecutive_breaches: number;
  consecutive_recoveries: number;
  current_status: GuardStatus;
  last_recommendation: GuardRecommendation;
  last_recommendation_time: string | null;
}

export interface GuardEvaluateResponse {
  assessment: GuardAssessment;
  state: GuardState;
}

// ── Monitoring worker ───────────────────────────────────────────────────────

export type MonitoringWorkerState = 'DISABLED' | 'RUNNING' | 'STOPPED' | 'UNAVAILABLE';

export interface MonitoringWorkerStatus {
  state: MonitoringWorkerState;
  enabled: boolean;
  is_running: boolean;
  poll_interval_seconds: number;
  window_minutes: number;
  started_at: string | null;
  last_cycle_at: string | null;
  last_cycle_evaluated_rollouts: number;
  last_error: string | null;
  last_error_type: string | null;
  last_error_at: string | null;
}

// ── Chronicle ───────────────────────────────────────────────────────────────

export type ChronicleEvidenceKind =
  | 'PRODUCTION'
  | 'SIMULATED'
  | 'OPERATOR_RECORDED'
  | 'SYSTEM_GENERATED';

export interface ChronicleEvent {
  event_id: string;
  stream_key: string;
  stream_sequence: number;
  event_type: string;
  schema_version: string;
  event_timestamp: string;
  recorded_timestamp: string;
  environment: string;
  feature_name: string;
  experiment_id: string | null;
  rollout_id: string | null;
  incident_id: string | null;
  correlation_id: string;
  source_component: string;
  evidence_kind: ChronicleEvidenceKind | string;
  payload: Record<string, unknown>;
  payload_hash: string;
  previous_event_hash: string | null;
  event_hash: string;
}

export interface ChronicleStreamSummary {
  stream_key: string;
  event_count: number;
  first_event_timestamp: string | null;
  last_event_timestamp: string | null;
  head_sequence: number;
  head_event_hash: string | null;
}

export interface StreamIntegrityResult {
  stream_key: string;
  is_valid: boolean;
  event_count: number;
  checked_at: string;
  errors: string[];
}

export interface ChronicleIntegrityResult {
  is_valid: boolean;
  checked_at: string;
  event_count: number;
  streams_checked: StreamIntegrityResult[];
  streams_skipped: string[];
  errors: string[];
}

export interface ChronicleSummary {
  total_events: number;
  stream_count: number;
  evidence_kind_counts: Record<string, number>;
  event_type_counts: Record<string, number>;
  first_event_timestamp: string | null;
  last_event_timestamp: string | null;
}

export interface ChronicleEventFilters {
  environment?: string;
  feature_name?: string;
  rollout_id?: string;
  incident_id?: string;
  correlation_id?: string;
  event_type?: string[];
  evidence_kind?: string[];
  start_time?: string;
  end_time?: string;
  limit?: number;
  offset?: number;
  ascending?: boolean;
}
