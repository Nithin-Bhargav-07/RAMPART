import { apiClient } from './client';
import type {
  PrometheusConnectRequest,
  PrometheusDisconnectResponse,
  PrometheusIntegrationStatus,
  PrometheusMetricMappings,
  PrometheusTestResponse,
} from '../types/domain';

/**
 * Retrieve the safe, credential-free Prometheus integration status.
 */
export async function getPrometheusStatus(): Promise<PrometheusIntegrationStatus> {
  return apiClient<PrometheusIntegrationStatus>('/api/v1/integrations/prometheus/');
}

/**
 * Validate and persist Prometheus connection settings.
 */
export async function connectPrometheus(
  payload: PrometheusConnectRequest
): Promise<PrometheusIntegrationStatus> {
  return apiClient<PrometheusIntegrationStatus>('/api/v1/integrations/prometheus/connect', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

/**
 * Test the currently saved Prometheus connection.
 */
export async function testPrometheusConnection(): Promise<PrometheusTestResponse> {
  return apiClient<PrometheusTestResponse>('/api/v1/integrations/prometheus/test', {
    method: 'POST',
  });
}

/**
 * List metric names exposed by the connected Prometheus instance.
 */
export async function listPrometheusMetrics(): Promise<string[]> {
  return apiClient<string[]>('/api/v1/integrations/prometheus/metrics');
}

/**
 * Persist metric and label mappings used by Guard.
 */
export async function updatePrometheusMappings(
  payload: PrometheusMetricMappings
): Promise<PrometheusIntegrationStatus> {
  return apiClient<PrometheusIntegrationStatus>('/api/v1/integrations/prometheus/mappings', {
    method: 'PUT',
    body: JSON.stringify(payload),
  });
}

/**
 * Disconnect Prometheus while retaining historical Chronicle evidence.
 */
export async function disconnectPrometheus(): Promise<PrometheusDisconnectResponse> {
  return apiClient<PrometheusDisconnectResponse>('/api/v1/integrations/prometheus/', {
    method: 'DELETE',
  });
}
