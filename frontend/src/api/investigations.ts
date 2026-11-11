import { apiClient } from './client';
import type {
  AssigneeUser,
  CreateInvestigationNoteRequest,
  CreateInvestigationRequest,
  Investigation,
  InvestigationNote,
  UpdateInvestigationRequest,
} from '../types/domain';

export async function listRolloutInvestigations(
  rolloutId: string
): Promise<Investigation[]> {
  return apiClient<Investigation[]>(
    `/api/v1/rollouts/${encodeURIComponent(rolloutId)}/investigations`
  );
}

export async function listEligibleAssignees(): Promise<AssigneeUser[]> {
  return apiClient<AssigneeUser[]>('/api/v1/investigations/assignees');
}

export async function getInvestigation(investigationId: string): Promise<Investigation> {
  return apiClient<Investigation>(`/api/v1/investigations/${encodeURIComponent(investigationId)}`);
}

export async function updateInvestigation(
  investigationId: string,
  payload: UpdateInvestigationRequest
): Promise<Investigation> {
  return apiClient<Investigation>(
    `/api/v1/investigations/${encodeURIComponent(investigationId)}`,
    {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }
  );
}

export async function listInvestigationNotes(
  investigationId: string
): Promise<InvestigationNote[]> {
  return apiClient<InvestigationNote[]>(
    `/api/v1/investigations/${encodeURIComponent(investigationId)}/notes`
  );
}

export async function addInvestigationNote(
  investigationId: string,
  payload: CreateInvestigationNoteRequest
): Promise<InvestigationNote> {
  return apiClient<InvestigationNote>(
    `/api/v1/investigations/${encodeURIComponent(investigationId)}/notes`,
    {
      method: 'POST',
      body: JSON.stringify(payload),
    }
  );
}

export async function createInvestigation(
  rolloutId: string,
  payload: CreateInvestigationRequest
): Promise<Investigation> {
  return apiClient<Investigation>(
    `/api/v1/rollouts/${encodeURIComponent(rolloutId)}/investigations`,
    {
      method: 'POST',
      body: JSON.stringify(payload),
    }
  );
}
