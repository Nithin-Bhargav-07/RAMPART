import { apiClient } from './client';

export interface WalkthroughStep {
  step_number: number;
  title: string;
  route: string;
  page_label: string;
  talking_point: string;
  what_to_highlight: string;
}

export interface DemoScenario {
  scenario_id: string;
  title: string;
  short_label: string;
  category: string;
  description: string;
  expected_outcome: string;
  application_areas: string[];
  primary_rollout_id?: string | null;
  walkthrough_steps: WalkthroughStep[];
}

export interface DemoStatusResponse {
  active: boolean;
  operating_mode: string;
  scenario_id?: string | null;
  loaded_at?: string | null;
  active_scenario?: DemoScenario | null;
}

export interface DemoScenarioCatalogResponse {
  active: boolean;
  active_scenario_id?: string | null;
  scenarios: DemoScenario[];
}

export async function getDemoStatus(): Promise<DemoStatusResponse> {
  return apiClient<DemoStatusResponse>('/api/v1/demo/status');
}

export async function listDemoScenarios(): Promise<DemoScenarioCatalogResponse> {
  return apiClient<DemoScenarioCatalogResponse>('/api/v1/demo/scenarios');
}

export async function loadDemoScenario(scenarioId: string): Promise<DemoStatusResponse> {
  return apiClient<DemoStatusResponse>(`/api/v1/demo/scenarios/${encodeURIComponent(scenarioId)}/load`, {
    method: 'POST',
  });
}

export async function resetDemoScenario(): Promise<DemoStatusResponse> {
  return apiClient<DemoStatusResponse>('/api/v1/demo/reset', {
    method: 'POST',
  });
}

export async function exitDemoMode(): Promise<DemoStatusResponse> {
  return apiClient<DemoStatusResponse>('/api/v1/demo/exit', {
    method: 'POST',
  });
}
