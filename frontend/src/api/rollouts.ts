import { apiClient } from './client';
import type {
  ChronicleTimelineEvent,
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
    `/api/v1/rollouts/${encodeURIComponent(rolloutId)}/chronicle`
  );
}
