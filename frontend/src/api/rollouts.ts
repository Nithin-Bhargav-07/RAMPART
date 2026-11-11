import { apiClient } from './client';
import type {
  ChronicleTimelineEvent,
  RolloutFlagsmithContext,
  RolloutLifecycleTransition,
  RolloutLifecycleTransitionRequest,
  RolloutSummary,
} from '../types/domain';

export interface ListRolloutsParams {
  feature_name?: string;
  environment?: string;
  status?: string;
}

export async function listRollouts(params?: ListRolloutsParams): Promise<RolloutSummary[]> {
  return apiClient<RolloutSummary[]>('/api/v1/rollouts/', {
    params: params as Record<string, string | number | boolean | undefined>,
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
): Promise<Record<string, unknown> | null> {
  try {
    return await apiClient<Record<string, unknown>>(
      `/api/v1/rollouts/${encodeURIComponent(rolloutId)}/gate/latest`
    );
  } catch {
    return null;
  }
}

export async function getLatestGuardAssessment(
  rolloutId: string
): Promise<Record<string, unknown> | null> {
  try {
    return await apiClient<Record<string, unknown>>(
      `/api/v1/rollouts/${encodeURIComponent(rolloutId)}/guard/latest`
    );
  } catch {
    return null;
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
): Promise<Record<string, unknown>> {
  return apiClient<Record<string, unknown>>(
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
): Promise<Record<string, unknown>> {
  return apiClient<Record<string, unknown>>(
    `/api/v1/rollouts/${encodeURIComponent(rolloutId)}/guard/evaluate`,
    {
      method: 'POST',
      body: JSON.stringify({ window_minutes: windowMinutes }),
    }
  );
}

