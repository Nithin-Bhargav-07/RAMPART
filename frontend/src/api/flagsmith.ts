import { apiClient } from './client';
import type {
  FlagsmithConnectRequest,
  FlagsmithConnectionTestResponse,
  FlagsmithDisconnectResponse,
  FlagsmithEnvironment,
  FlagsmithIntegrationStatus,
  FlagsmithProject,
  FlagsmithSelectionRequest,
  FlagsmithSnapshotSummary,
} from '../types/domain';

/**
 * Retrieve current Flagsmith integration configuration and status.
 */
export async function getFlagsmithStatus(): Promise<FlagsmithIntegrationStatus> {
  return apiClient<FlagsmithIntegrationStatus>('/api/v1/integrations/flagsmith/');
}

/**
 * Save and validate initial Flagsmith connection credentials.
 */
export async function connectFlagsmith(
  payload: FlagsmithConnectRequest
): Promise<FlagsmithIntegrationStatus> {
  return apiClient<FlagsmithIntegrationStatus>('/api/v1/integrations/flagsmith/connect', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

/**
 * Test the currently saved Flagsmith connection and credentials.
 */
export async function testFlagsmithConnection(): Promise<FlagsmithConnectionTestResponse> {
  return apiClient<FlagsmithConnectionTestResponse>('/api/v1/integrations/flagsmith/test', {
    method: 'POST',
  });
}

/**
 * List all projects accessible with the configured Master API Key.
 */
export async function listFlagsmithProjects(): Promise<FlagsmithProject[]> {
  return apiClient<FlagsmithProject[]>('/api/v1/integrations/flagsmith/projects');
}

/**
 * List all environments belonging to a specific Flagsmith project.
 */
export async function listFlagsmithEnvironments(
  projectId: number
): Promise<FlagsmithEnvironment[]> {
  return apiClient<FlagsmithEnvironment[]>(
    `/api/v1/integrations/flagsmith/projects/${encodeURIComponent(projectId)}/environments`
  );
}

/**
 * Save target project and environment selection.
 */
export async function saveFlagsmithSelection(
  payload: FlagsmithSelectionRequest
): Promise<FlagsmithIntegrationStatus> {
  return apiClient<FlagsmithIntegrationStatus>('/api/v1/integrations/flagsmith/selection', {
    method: 'PUT',
    body: JSON.stringify(payload),
  });
}

/**
 * Trigger immediate retrieval and persistence of a fresh configuration snapshot.
 */
export async function refreshFlagsmithSnapshot(): Promise<FlagsmithSnapshotSummary> {
  return apiClient<FlagsmithSnapshotSummary>('/api/v1/integrations/flagsmith/snapshot', {
    method: 'POST',
  });
}

/**
 * Retrieve metadata summary for the latest persisted configuration snapshot.
 */
export async function getLatestFlagsmithSnapshot(): Promise<FlagsmithSnapshotSummary> {
  return apiClient<FlagsmithSnapshotSummary>('/api/v1/integrations/flagsmith/snapshot/latest');
}

/**
 * List stored configuration snapshots with optional filtering.
 */
export async function listFlagsmithSnapshots(params?: {
  environment_id?: number;
  trusted_only?: boolean;
  limit?: number;
}): Promise<FlagsmithSnapshotSummary[]> {
  return apiClient<FlagsmithSnapshotSummary[]>('/api/v1/integrations/flagsmith/snapshots', {
    params: params as Record<string, string | number | boolean | undefined>,
  });
}

/**
 * Disconnect Flagsmith integration while retaining historical evidence and snapshots.
 */
export async function disconnectFlagsmith(
  confirm = true
): Promise<FlagsmithDisconnectResponse> {
  return apiClient<FlagsmithDisconnectResponse>('/api/v1/integrations/flagsmith/', {
    method: 'DELETE',
    body: JSON.stringify({ confirm }),
  });
}

