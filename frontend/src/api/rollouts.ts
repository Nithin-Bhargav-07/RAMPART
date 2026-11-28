import { apiClient, ApiClientError } from './client';
import type {
  ChronicleTimelineEvent,
  CreateRolloutRequest,
  RolloutFlagsmithContext,
  RolloutLifecycleTransition,
  RolloutLifecycleTransitionRequest,
  RolloutSummary,
} from '../types/domain';
import type {
  GateAssessment,
  GuardAssessment,
  GuardEvaluateResponse,
} from '../types/safety';

export interface ListRolloutsParams {
  feature_name?: string;
  environment?: string;
  status?: string;
  provenance?: string;
  operating_mode?: string;
}

export async function listRollouts(params?: ListRolloutsParams): Promise<RolloutSummary[]> {
  return apiClient<RolloutSummary[]>('/api/v1/rollouts/', {
    params: params as Record<string, string | number | boolean | undefined>,
  });
}

export async function createRollout(payload: CreateRolloutRequest): Promise<RolloutSummary> {
  return apiClient<RolloutSummary>('/api/v1/rollouts/', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function getRollout(rolloutId: string): Promise<RolloutSummary> {
  return apiClient<RolloutSummary>(`/api/v1/rollouts/${encodeURIComponent(rolloutId)}`);
}

export async function getRolloutLifecycle(
  rolloutId: string
): Promise<RolloutLifecycleTransition[]> {
  return apiClient<RolloutLifecycleTransition[]>(
    `/api/v1/rollouts/${encodeURIComponent(rolloutId)}/lifecycle`
  );
}

export async function transitionRolloutLifecycle(
  rolloutId: string,
  payload: RolloutLifecycleTransitionRequest
): Promise<RolloutLifecycleTransition> {
  return apiClient<RolloutLifecycleTransition>(
    `/api/v1/rollouts/${encodeURIComponent(rolloutId)}/lifecycle`,
    {
      method: 'POST',
      body: JSON.stringify(payload),
    }
  );
}

export async function getRolloutChronicle(
  rolloutId: string
): Promise<ChronicleTimelineEvent[]> {
  return apiClient<ChronicleTimelineEvent[]>(
    `/api/v1/rollouts/${encodeURIComponent(rolloutId)}/timeline`
  );
}

export async function getLatestGateAssessment(
  rolloutId: string
): Promise<GateAssessment | null> {
  try {
    return await apiClient<GateAssessment>(
      `/api/v1/rollouts/${encodeURIComponent(rolloutId)}/gate/latest`
    );
  } catch (err) {
    // A 404 means "never evaluated", which is a valid empty state. Every other
    // failure (auth, storage, server) must surface to the caller.
    if (err instanceof ApiClientError && err.status === 404) {
      return null;
    }
    throw err;
  }
}

export async function getLatestGuardAssessment(
  rolloutId: string
): Promise<GuardAssessment | null> {
  try {
    return await apiClient<GuardAssessment>(
      `/api/v1/rollouts/${encodeURIComponent(rolloutId)}/guard/latest`
    );
  } catch (err) {
    if (err instanceof ApiClientError && err.status === 404) {
      return null;
    }
    throw err;
  }
}

export async function getRolloutFlagsmithContext(
  rolloutId: string
): Promise<RolloutFlagsmithContext> {
  return apiClient<RolloutFlagsmithContext>(
    `/api/v1/rollouts/${encodeURIComponent(rolloutId)}/flagsmith`
  );
}

export async function evaluateGate(
  rolloutId: string,
  strictReadiness: boolean = false
): Promise<GateAssessment> {
  return apiClient<GateAssessment>(
    `/api/v1/rollouts/${encodeURIComponent(rolloutId)}/gate/evaluate`,
    {
      method: 'POST',
      body: JSON.stringify({ strict_readiness: strictReadiness }),
    }
  );
}

export async function evaluateGuard(
  rolloutId: string,
  windowMinutes: number = 5
): Promise<GuardEvaluateResponse> {
  return apiClient<GuardEvaluateResponse>(
    `/api/v1/rollouts/${encodeURIComponent(rolloutId)}/guard/evaluate`,
    {
      method: 'POST',
      body: JSON.stringify({ window_minutes: windowMinutes }),
    }
  );
}

