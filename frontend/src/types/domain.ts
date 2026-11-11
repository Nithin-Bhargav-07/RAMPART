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

