import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import { ApiClientError } from '../../api/client';
import { GuardPage } from './GuardPage';
import * as rolloutApi from '../../api/rollouts';
import * as healthApi from '../../api/health';
import type { RolloutSummary } from '../../types/domain';

vi.mock('../../context/AuthContext', () => ({
  useAuth: () => ({ user: { username: 'admin', role: 'ADMIN' } }),
}));

vi.mock('../../api/rollouts', () => ({
  listRollouts: vi.fn(),
  getLatestGuardAssessment: vi.fn(),
  evaluateGuard: vi.fn(),
}));

vi.mock('../../api/health', () => ({
  getMonitoringWorkerStatus: vi.fn(),
}));

const ROLLOUT: RolloutSummary = {
  rollout_id: 'rollout-test-1',
  feature_name: 'checkout_button',
  environment: 'production',
  environment_name: 'production',
  experiment_id: 'exp-test-1',
  snapshot_id: 'snap-test-1',
  project_name: 'Web Store',
  status: 'ACTIVE',
  is_experiment: false,
  rollout_type: 'CANARY',
  control_variant: 'control',
  treatment_variants: ['treatment'],
  config_version: '1',
  config_fingerprint: 'f'.repeat(64),
  created_at: '2026-11-19T00:00:00Z',
  updated_at: '2026-11-19T00:00:00Z',
};

const WORKER_STATUS = {
  state: 'DISABLED',
  enabled: false,
  poll_interval_seconds: 60,
  window_minutes: 5,
  last_cycle_at: null,
  last_cycle_evaluated_rollouts: 0,
  last_error: null,
  last_error_type: null,
  last_error_at: null,
};

function renderPage() {
  return render(
    <MemoryRouter>
      <GuardPage />
    </MemoryRouter>
  );
}

describe('GuardPage assessment loading', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(rolloutApi.listRollouts).mockResolvedValue([ROLLOUT]);
    vi.mocked(healthApi.getMonitoringWorkerStatus).mockResolvedValue(WORKER_STATUS as never);
  });

  it('treats a 404 as the documented no-assessment empty state', async () => {
    vi.mocked(rolloutApi.getLatestGuardAssessment).mockRejectedValue(
      new ApiClientError('No Guard assessment has been recorded for this rollout.', 404)
    );

    renderPage();

    await waitFor(() =>
      expect(
        screen.getByText(/No Guard assessment has been recorded for this rollout/i)
      ).toBeInTheDocument()
    );
    expect(screen.queryByText(/Guard request failed/i)).not.toBeInTheDocument();
  });

  it('surfaces a 424 as an unavailable-dependency error', async () => {
    vi.mocked(rolloutApi.getLatestGuardAssessment).mockRejectedValue(
      new ApiClientError('Prometheus is not configured.', 424)
    );

    renderPage();

    await waitFor(() =>
      expect(screen.getByText(/Dependency unavailable/i)).toBeInTheDocument()
    );
    expect(screen.queryByText(/No Guard assessment has been recorded/i)).not.toBeInTheDocument();
  });
});
