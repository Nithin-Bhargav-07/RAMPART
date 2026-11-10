import { apiClient } from './client';
import type { HealthStatus, ReadinessStatus } from '../types/domain';

export async function getHealth(): Promise<HealthStatus> {
  return apiClient<HealthStatus>('/api/v1/health');
}

export async function getReadiness(): Promise<ReadinessStatus> {
  return apiClient<ReadinessStatus>('/api/v1/ready');
}
