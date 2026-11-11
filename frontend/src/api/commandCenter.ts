import { apiClient } from './client';
import type {
  AttentionQueueItem,
  CommandCenterActivityItem,
  CommandCenterSummaryResponse,
  RecommendedActionItem,
} from '../types/domain';

export async function getCommandCenterSummary(): Promise<CommandCenterSummaryResponse> {
  return apiClient<CommandCenterSummaryResponse>('/api/v1/command-center/summary');
}

export async function getAttentionQueue(): Promise<AttentionQueueItem[]> {
  return apiClient<AttentionQueueItem[]>('/api/v1/command-center/attention-queue');
}

export async function getActivityFeed(hours: number = 24): Promise<CommandCenterActivityItem[]> {
  return apiClient<CommandCenterActivityItem[]>('/api/v1/command-center/activity', {
    params: { hours },
  });
}

export async function getRecommendedActions(): Promise<RecommendedActionItem[]> {
  return apiClient<RecommendedActionItem[]>('/api/v1/command-center/recommendations');
}

