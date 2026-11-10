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
}

export interface ReadinessStatus {
  status: string;
  database: string;
}

export interface RolloutSummary {
  rollout_id: string;
  feature_name: string;
  environment: string;
  experiment_id: string;
  snapshot_id?: string | null;
  status: string;
  is_experiment: boolean;
  rollout_type: string;
  control_variant: string;
  treatment_variants: string[];
  config_version: string;
  config_fingerprint: string;
  last_gate_status?: string | null;
  last_guard_status?: string | null;
  last_guard_recommendation?: string | null;
  created_at: string;
  updated_at: string;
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
  latest_snapshot_fingerprint?: string | null;
  latest_snapshot_completeness?: string | null;
}

export interface PrometheusIntegrationStatus {
  is_configured: boolean;
  status: string;
  server_url?: string | null;
  last_connection_test_at?: string | null;
  last_connection_test_success?: boolean | null;
  last_connection_test_error?: string | null;
  last_successful_connection_at?: string | null;
}
