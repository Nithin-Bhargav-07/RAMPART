import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import { ApiClientError } from '../../api/client';
import { GatePage } from './GatePage';
import * as rolloutApi from '../../api/rollouts';
import type { RolloutSummary } from '../../types/domain';

vi.mock('../../context/AuthContext', () => ({
  useAuth: () => ({ user: { username: 'admin', role: 'ADMIN' } }),
}));

vi.mock('../../api/rollouts', () => ({
  listRollouts: vi.fn(),
  getLatestGateAssessment: vi.fn(),
  evaluateGate: vi.fn(),
}));

const ROLLOUT: RolloutSummary = {
  rollout_id: 'rollout-test-1',
  feature_name: 'checkout_button',
  environment: 'production',
  environment_name: 'production',
  experiment_id: 'exp-test-1',
  snapshot_id: 'snap-test-1',
  project_name: 'Web Store',
  status: 'GATE_EVALUATED',
  is_experiment: false,
  rollout_type: 'CANARY',
  control_variant: 'control',
  treatment_variants: ['treatment'],
  config_version: '1',
  config_fingerprint: 'f'.repeat(64),
  created_at: '2026-11-19T00:00:00Z',
  updated_at: '2026-11-19T00:00:00Z',
};

function renderPage() {
  return render(
    <MemoryRouter>
      <GatePage />
    </MemoryRouter>
  );
}

describe('GatePage assessment loading', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(rolloutApi.listRollouts).mockResolvedValue([ROLLOUT]);
  });

  it('treats a 404 as the documented no-assessment empty state', async () => {
    vi.mocked(rolloutApi.getLatestGateAssessment).mockRejectedValue(
      new ApiClientError('No Gate assessment has been evaluated for this rollout.', 404)
    );

    renderPage();

    await waitFor(() =>
      expect(
        screen.getByText(/No Gate assessment has been recorded for this rollout/i)
      ).toBeInTheDocument()
    );

    expect(screen.queryByText(/Gate request failed/i)).not.toBeInTheDocument();
  });

  it('shows an explicit error for a 403 instead of an empty state', async () => {
    vi.mocked(rolloutApi.getLatestGateAssessment).mockRejectedValue(
      new ApiClientError('Forbidden', 403)
    );

    renderPage();

    await waitFor(() =>
      expect(screen.getByText(/Operator role required/i)).toBeInTheDocument()
    );
    expect(screen.queryByText(/No Gate assessment has been recorded/i)).not.toBeInTheDocument();
  });
});
