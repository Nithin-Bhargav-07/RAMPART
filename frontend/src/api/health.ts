import { apiClient } from './client';
import type { HealthStatus, ReadinessStatus } from '../types/domain';
import type { MonitoringWorkerStatus } from '../types/safety';

export async function getHealth(): Promise<HealthStatus> {
  return apiClient<HealthStatus>('/api/v1/health');
}

export async function getReadiness(): Promise<ReadinessStatus> {
  return apiClient<ReadinessStatus>('/api/v1/ready');
}

export async function getMonitoringWorkerStatus(): Promise<MonitoringWorkerStatus> {
  return apiClient<MonitoringWorkerStatus>('/api/v1/health/monitoring-worker');
}
