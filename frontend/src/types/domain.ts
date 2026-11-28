export type StatusLevel =
  | 'HEALTHY'
  | 'WARNING'
  | 'CRITICAL'
  | 'INSUFFICIENT_EVIDENCE'
  | 'READY'
  | 'BLOCKED'
  | 'CONNECTED'
  | 'DISCONNECTED'
  | 'FAILED'
  | 'PENDING';

export type GateDecision = 'READY' | 'BLOCKED';

export type GuardRecommendation = 'PROCEED' | 'HOLD' | 'ROLLBACK';

export interface HealthStatus {
  status: string;
  version?: string;
  environment?: string;
  operating_mode?: string;
}

export interface ReadinessStatus {
  status: string;
  database: string;
}

export interface RolloutSummary {
  rollout_id: string;
  feature_name: string;
  environment: string;
  environment_name?: string | null;
  experiment_id: string;
  snapshot_id?: string | null;
  project_name?: string | null;
  status: string;
  is_experiment: boolean;
  rollout_type: string;
  control_variant: string;
  treatment_variants: string[];
  variant_allocations?: Array<{
    variant: string;
    percentage: number;
  }>;
  required_metrics?: string[];
  minimum_traffic_per_window?: number;
  config_version: string;
  config_fingerprint: string;
  last_gate_status?: string | null;
  last_gate_assessment?: Record<string, unknown> | null;
  last_guard_status?: string | null;
  last_guard_recommendation?: string | null;
  last_guard_assessment?: Record<string, unknown> | null;
  evidence_quality?: string | null;
  last_evaluated_at?: string | null;
  consecutive_breaches?: number;
  snapshot_provenance?: string | null;
  provenance_classification?: 'LIVE' | 'DEMO' | 'HISTORICAL_TEST' | 'UNVERIFIED';
  is_live_provenance?: boolean;
  is_synthetic?: boolean;
  is_historical_test?: boolean;
  gate_evidence_kind?: 'LIVE' | 'SIMULATED' | 'MISSING' | 'UNVERIFIED';
  guard_evidence_kind?: 'LIVE' | 'SIMULATED' | 'MISSING' | 'UNVERIFIED';
  operating_mode?: 'OPERATIONAL' | 'DEMO' | 'TEST';
  created_at: string;
  updated_at: string;
}

export interface FlagsmithFeatureContext {
  id?: number | null;
  name: string;
  type: string;
  default_enabled: boolean;
  initial_value: unknown;
  description?: string | null;
  multivariate_options?: Array<{
    id: number;
    type: string;
    value: unknown;
    default_percentage_allocation: number;
  }>;
}

export interface FlagsmithFeatureStateContext {
  id?: number | null;
  enabled: boolean;
  value: unknown;
  version?: number | null;
  version_uuid?: string | null;
  live_from?: string | null;
  multivariate_allocations?: Array<{
    multivariate_feature_option_id: number;
    percentage_allocation: number;
    option_value?: unknown;
  }>;
}

export interface FlagsmithSegmentContext {
  id: number;
  name: string;
  description?: string | null;
  rules?: Array<{
    type?: string;
    conditions?: Array<{
      operator: string;
      property: string;
      value: unknown;
    }>;
  }>;
}

export interface RolloutFlagsmithContext {
  rollout_id: string;
  feature_name: string;
  environment: string;
  environment_name?: string | null;
  project_name?: string | null;
  project_id?: number | null;
  environment_id?: number | null;
  snapshot_id?: string | null;
  has_snapshot: boolean;
  is_trusted: boolean;
  is_complete?: boolean;
  provenance?: 'FLAGSMITH_LIVE' | 'SYNTHETIC_FIXTURE' | 'LOCAL_IMPORT' | null;
  is_live_provenance?: boolean;
  is_synthetic?: boolean;
  provenance_classification?: 'LIVE' | 'DEMO' | 'HISTORICAL_TEST' | 'UNVERIFIED';
  is_historical_test?: boolean;
  gate_evidence_kind?: 'LIVE' | 'SIMULATED' | 'MISSING' | 'UNVERIFIED';
  guard_evidence_kind?: 'LIVE' | 'SIMULATED' | 'MISSING' | 'UNVERIFIED';
  operating_mode?: 'OPERATIONAL' | 'DEMO' | 'TEST';
  integration_id?: number | null;
  completeness?: string | null;
  fingerprint?: string | null;
  retrieved_at?: string | null;
  issues: string[];
  flagsmith_url?: string | null;
  feature?: FlagsmithFeatureContext | null;
  feature_state?: FlagsmithFeatureStateContext | null;
  segments: FlagsmithSegmentContext[];
  multivariate_options: unknown[];
  configured_allocations: Array<{
    variant: string;
    percentage: number;
  }>;
  observed_distribution?: Record<string, number> | null;
  boundary_notice?: string;
}

export interface ChronicleTimelineEvent {
  event_id: string;
  event_type: string;
  event_timestamp: string;
  source_component: string;
  evidence_kind: string;
  payload: Record<string, unknown>;
  event_hash: string;
}

export interface FlagsmithIntegrationStatus {
  is_configured: boolean;
  status: string;
  api_url?: string | null;
  master_api_key_last_four?: string | null;
  selected_project_id?: number | null;
  selected_project_name?: string | null;
  selected_environment_id?: number | null;
  selected_environment_name?: string | null;
  last_connection_test_at?: string | null;
  last_connection_test_success?: boolean | null;
  last_connection_test_error?: string | null;
  last_successful_connection_at?: string | null;
  last_snapshot_retrieval_at?: string | null;
  has_trusted_snapshot?: boolean;
  has_live_snapshot?: boolean;
  latest_snapshot_provenance?: string | null;
  latest_snapshot_fingerprint?: string | null;
  latest_snapshot_completeness?: string | null;
  snapshot_freshness_seconds?: number | null;
  is_snapshot_stale?: boolean;
}

export interface FlagsmithConnectRequest {
  api_url: string;
  master_api_key: string;
}

export interface FlagsmithConnectionTestResponse {
  success: boolean;
  stage: string;
  error_type?: string | null;
  error_message?: string | null;
  tested_at: string;
  details?: Record<string, unknown>;
}

export interface FlagsmithProject {
  id: number;
  name: string;
  organisation?: number | null;
  hide_disabled_flags: boolean;
}

export interface FlagsmithEnvironment {
  id: number;
  name: string;
  project_id: number;
  use_v2_feature_versioning: boolean;
  allow_client_traits: boolean;
  api_key_masked?: string | null;
}

export interface FlagsmithSelectionRequest {
  project_id: number;
  environment_id: number;
}

export interface FlagsmithSnapshotSummary {
  snapshot_id: string;
  project_id: number;
  project_name: string;
  environment_id: number;
  environment_name: string;
  fingerprint: string;
  completeness: string;
  is_trusted: boolean;
  is_complete?: boolean;
  provenance?: 'FLAGSMITH_LIVE' | 'SYNTHETIC_FIXTURE' | 'LOCAL_IMPORT';
  is_live_provenance?: boolean;
  integration_id?: number | null;
  features_count: number;
  feature_states_count: number;
  segments_count: number;
  feature_segments_count: number;
  issues: string[];
  feature_names?: string[];
  retrieved_at: string;
  created_at: string;
}

export interface FlagsmithDisconnectResponse {
  success: boolean;
  message: string;
  historical_evidence_retained: boolean;
}

export interface PrometheusIntegrationStatus {
  is_configured: boolean;
  status: string;
  api_url?: string | null;
  auth_type?: string | null;
  verify_tls?: boolean;
  metric_mappings?: Record<string, unknown>;
  last_connection_test_at?: string | null;
  last_connection_test_success?: boolean | null;
  last_connection_test_error?: string | null;
  last_successful_connection_at?: string | null;
}

export type PrometheusAuthType = 'NONE' | 'BASIC' | 'BEARER';

export interface PrometheusConnectRequest {
  api_url: string;
  auth_type?: PrometheusAuthType;
  username?: string | null;
  password?: string | null;
  bearer_token?: string | null;
  verify_tls?: boolean;
}

export interface PrometheusTestResponse {
  success: boolean;
  stage: string;
  error_type?: string | null;
  error_message?: string | null;
  tested_at: string;
  details: Record<string, unknown>;
}

export interface PrometheusMetricMappings {
  evaluations_metric?: string | null;
  http_requests_metric?: string | null;
  latency_bucket_metric?: string | null;
  feature_label?: string | null;
  variant_label?: string | null;
  outcome_label?: string | null;
  error_outcome_value?: string | null;
  success_outcome_value?: string | null;
  extra_labels?: Record<string, string>;
  custom_traffic_query?: string | null;
  custom_error_query?: string | null;
  custom_latency_p95_query?: string | null;
}

export interface PrometheusDisconnectResponse {
  message: string;
}

export type RolloutLifecycleState =
  | 'DRAFT'
  | 'GATE_EVALUATED'
  | 'ACTIVE'
  | 'PAUSED'
  | 'SUCCESSFULLY_COMPLETED'
  | 'STOPPED'
  | 'ROLLED_BACK'
  | 'CANCELLED';

export interface RolloutLifecycleTransition {
  id: string;
  rollout_id: string;
  from_state: RolloutLifecycleState;
  to_state: RolloutLifecycleState;
  actor_id?: number | null;
  actor_username: string;
  reason?: string | null;
  created_at: string;
}

export interface RolloutLifecycleTransitionRequest {
  target_state: RolloutLifecycleState;
  reason?: string | null;
}

export interface CreateRolloutRequest {
  snapshot_id: string;
  feature_name: string;
  canary_percentage?: number | null;
  guard_policy?: Record<string, any> | null;
  required_metrics?: string[] | null;
  minimum_traffic_per_window?: number;
}

export type InvestigationStatus =
  | 'OPEN'
  | 'ACKNOWLEDGED'
  | 'INVESTIGATING'
  | 'RESOLVED'
  | 'DISMISSED';

export type InvestigationSeverity =
  | 'CRITICAL'
  | 'WARNING'
  | 'INFORMATIONAL';

export interface InvestigationNote {
  id: string;
  investigation_id: string;
  author_id?: number | null;
  author_username: string;
  author_role: string;
  content: string;
  created_at: string;
}

export interface CreateInvestigationNoteRequest {
  content: string;
}

export interface Investigation {
  id: string;
  rollout_id: string;
  finding_key: string;
  title: string;
  description: string;
  severity: InvestigationSeverity;
  status: InvestigationStatus;
  assignee_id?: number | null;
  assignee_username?: string | null;
  created_by_id?: number | null;
  created_by_username?: string | null;
  first_seen_at: string;
  last_seen_at: string;
  occurrence_count: number;
  evidence_snapshot: Record<string, unknown>;
  evaluation_history: Array<Record<string, unknown>>;
  resolution_reason?: string | null;
  resolved_at?: string | null;
  resolved_by_id?: number | null;
  resolved_by_username?: string | null;
  created_at: string;
  updated_at: string;
  notes?: InvestigationNote[];
}

export interface CreateInvestigationRequest {
  finding_key: string;
  title: string;
  description: string;
  severity: InvestigationSeverity;
  evidence_snapshot?: Record<string, unknown>;
  assignee_id?: number | null;
}

export interface UpdateInvestigationRequest {
  status?: InvestigationStatus | null;
  assignee_id?: number | null;
  resolution_reason?: string | null;
}

export interface AssigneeUser {
  id: number;
  username: string;
  full_name?: string | null;
  role: string;
}

export type MonitoringOverallStatus =
  | 'BOTH_CONNECTED_HEALTHY'
  | 'ONE_UNAVAILABLE'
  | 'BOTH_UNAVAILABLE'
  | 'DEGRADED';

export interface MonitoringIntegrationHealth {
  is_configured: boolean;
  is_connected: boolean;
  status: string;
  target_info?: string | null;
  last_activity_at?: string | null;
  freshness_seconds?: number | null;
  has_trusted_evidence: boolean;
  latest_snapshot_provenance?: string | null;
  last_error?: string | null;
}

export interface CommandCenterSummaryResponse {
  active_rollouts_count: number;
  needs_attention_count: number;
  needs_attention_breakdown: Record<string, number>;
  gate_assessments_24h_count: number;
  gate_assessments_breakdown: Record<string, number>;
  monitoring_status: string;
  monitoring_label: string;
  flagsmith_health: MonitoringIntegrationHealth;
  prometheus_health: MonitoringIntegrationHealth;
  last_refreshed_at: string;
  operating_mode?: string;
  demo_rollouts_count?: number;
  historical_test_rollouts_count?: number;
  total_rollouts_count?: number;
  demo_attention_count?: number;
}

export interface AttentionQueueMetricDetails {
  metric_name: string;
  observed_value?: number | null;
  observed_value_formatted: string;
  control_value?: number | null;
  treatment_value?: number | null;
  has_valid_comparison: boolean;
  absolute_difference?: number | null;
  relative_difference?: number | null;
  sample_count_control?: number | null;
  sample_count_treatment?: number | null;
  window_start?: string | null;
  window_end?: string | null;
  configured_threshold?: number | null;
  evidence_freshness_seconds?: number | null;
  evidence_quality: string;
  guard_recommendation: string;
}

export interface AttentionQueueItem {
  rollout_id: string;
  feature_name: string;
  project_name?: string | null;
  environment: string;
  environment_name?: string | null;
  lifecycle_status: string;
  guard_status: string;
  investigation_status: string;
  highest_severity: string;
  main_metric: string;
  observed_value?: number | null;
  observed_value_formatted: string;
  evidence_quality: string;
  duration_sustained_breach?: string | null;
  last_evaluated_at?: string | null;
  assigned_operator?: string | null;
  provenance_classification?: 'LIVE' | 'DEMO' | 'HISTORICAL_TEST' | 'UNVERIFIED';
  is_synthetic?: boolean;
  is_historical_test?: boolean;
  evidence_kind?: string;
  investigations: Investigation[];
  metric_details?: AttentionQueueMetricDetails | null;
}

export interface CommandCenterActivityItem {
  event_id: string;
  event_type: string;
  description: string;
  feature_name?: string | null;
  rollout_id?: string | null;
  actor_username?: string | null;
  timestamp: string;
  evidence_kind: string;
}

export interface RecommendedActionItem {
  id: string;
  title: string;
  reason: string;
  target: string;
  evidence: string;
  action_type: string;
  action_url: string;
  action_label: string;
  severity: string;
  required_role: string;
}


