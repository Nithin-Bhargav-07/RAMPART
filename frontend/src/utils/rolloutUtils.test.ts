import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  filterRollouts,
  mapStatusToLifecycleTab,
  isValidCanaryPercentage,
  isLiveProvenanceRequiredForEnvironment,
  isSnapshotEligibleForEnvironment,
} from './rolloutUtils.ts';
import type { RolloutSummary } from '../types/domain.ts';

const MOCK_ROLLOUTS: RolloutSummary[] = [
  {
    rollout_id: 'rollout-draft-1',
    feature_name: 'new_checkout',
    environment: 'production',
    project_name: 'CoreApp',
    status: 'DRAFT',
    created_at: '2026-11-19T00:00:00Z',
    updated_at: '2026-11-19T00:00:00Z',
  },
  {
    rollout_id: 'rollout-gate-1',
    feature_name: 'payment_v2',
    environment: 'staging',
    project_name: 'Payments',
    status: 'GATE_EVALUATED',
    created_at: '2026-11-19T01:00:00Z',
    updated_at: '2026-11-19T01:00:00Z',
  },
  {
    rollout_id: 'rollout-active-1',
    feature_name: 'search_ai',
    environment: 'production',
    project_name: 'Search',
    status: 'ACTIVE',
    created_at: '2026-11-19T02:00:00Z',
    updated_at: '2026-11-19T02:00:00Z',
  },
  {
    rollout_id: 'rollout-paused-1',
    feature_name: 'video_player',
    environment: 'staging',
    project_name: 'Media',
    status: 'PAUSED',
    created_at: '2026-11-19T03:00:00Z',
    updated_at: '2026-11-19T03:00:00Z',
  },
  {
    rollout_id: 'rollout-completed-1',
    feature_name: 'dark_mode',
    environment: 'production',
    project_name: 'CoreApp',
    status: 'SUCCESSFULLY_COMPLETED',
    created_at: '2026-11-19T04:00:00Z',
    updated_at: '2026-11-19T04:00:00Z',
  },
  {
    rollout_id: 'rollout-stopped-1',
    feature_name: 'experimental_crypto',
    environment: 'production',
    project_name: 'Crypto',
    status: 'STOPPED',
    created_at: '2026-11-19T05:00:00Z',
    updated_at: '2026-11-19T05:00:00Z',
  },
  {
    rollout_id: 'rollout-rolled-back-1',
    feature_name: 'auth_v3',
    environment: 'production',
    project_name: 'Auth',
    status: 'ROLLED_BACK',
    created_at: '2026-11-19T06:00:00Z',
    updated_at: '2026-11-19T06:00:00Z',
  },
  {
    rollout_id: 'rollout-cancelled-1',
    feature_name: 'legacy_cleanup',
    environment: 'dev',
    project_name: 'CoreApp',
    status: 'CANCELLED',
    created_at: '2026-11-19T07:00:00Z',
    updated_at: '2026-11-19T07:00:00Z',
  },
];

test('mapStatusToLifecycleTab: maps all 8 backend lifecycle states correctly', () => {
  assert.equal(mapStatusToLifecycleTab('DRAFT'), 'evaluating');
  assert.equal(mapStatusToLifecycleTab('GATE_EVALUATED'), 'evaluating');
  assert.equal(mapStatusToLifecycleTab('ACTIVE'), 'active');
  assert.equal(mapStatusToLifecycleTab('PAUSED'), 'active');
  assert.equal(mapStatusToLifecycleTab('SUCCESSFULLY_COMPLETED'), 'completed');
  assert.equal(mapStatusToLifecycleTab('STOPPED'), 'terminated');
  assert.equal(mapStatusToLifecycleTab('ROLLED_BACK'), 'terminated');
  assert.equal(mapStatusToLifecycleTab('CANCELLED'), 'terminated');
  assert.equal(mapStatusToLifecycleTab('NON_EXISTENT_STATE'), 'unknown');
});

test('filterRollouts: tab filtering honors exact lifecycle statuses', () => {
  const all = filterRollouts(MOCK_ROLLOUTS, 'all');
  assert.equal(all.length, 8);

  const evaluating = filterRollouts(MOCK_ROLLOUTS, 'evaluating');
  assert.equal(evaluating.length, 2);
  assert.deepEqual(evaluating.map((r) => r.status), ['DRAFT', 'GATE_EVALUATED']);

  const active = filterRollouts(MOCK_ROLLOUTS, 'active');
  assert.equal(active.length, 2);
  assert.deepEqual(active.map((r) => r.status), ['ACTIVE', 'PAUSED']);

  const completed = filterRollouts(MOCK_ROLLOUTS, 'completed');
  assert.equal(completed.length, 1);
  assert.equal(completed[0].status, 'SUCCESSFULLY_COMPLETED');

  const terminated = filterRollouts(MOCK_ROLLOUTS, 'terminated');
  assert.equal(terminated.length, 3);
  assert.deepEqual(terminated.map((r) => r.status), ['STOPPED', 'ROLLED_BACK', 'CANCELLED']);
});

test('filterRollouts: text search matches feature, ID, and project', () => {
  const byFeature = filterRollouts(MOCK_ROLLOUTS, 'all', 'new_checkout');
  assert.equal(byFeature.length, 1);
  assert.equal(byFeature[0].rollout_id, 'rollout-draft-1');

  const byId = filterRollouts(MOCK_ROLLOUTS, 'all', 'active-1');
  assert.equal(byId.length, 1);
  assert.equal(byId[0].feature_name, 'search_ai');

  const byProject = filterRollouts(MOCK_ROLLOUTS, 'all', 'CoreApp');
  assert.equal(byProject.length, 3);
});

test('filterRollouts: environment filter isolates environments', () => {
  const staging = filterRollouts(MOCK_ROLLOUTS, 'all', '', 'staging');
  assert.equal(staging.length, 2);
  assert.ok(staging.every((r) => r.environment === 'staging'));

  const dev = filterRollouts(MOCK_ROLLOUTS, 'all', '', 'dev');
  assert.equal(dev.length, 1);
  assert.equal(dev[0].rollout_id, 'rollout-cancelled-1');
});

test('isValidCanaryPercentage: strictly enforces 0 to 100 percentage range', () => {
  assert.equal(isValidCanaryPercentage(0), true);
  assert.equal(isValidCanaryPercentage(5), true);
  assert.equal(isValidCanaryPercentage(10.5), true);
  assert.equal(isValidCanaryPercentage(100), true);
  assert.equal(isValidCanaryPercentage('25'), true);

  assert.equal(isValidCanaryPercentage(-1), false);
  assert.equal(isValidCanaryPercentage(100.1), false);
  assert.equal(isValidCanaryPercentage('abc'), false);
  assert.equal(isValidCanaryPercentage(null), false);
  assert.equal(isValidCanaryPercentage(undefined), false);
});

test('isLiveProvenanceRequiredForEnvironment: correctly identifies production and staging environments', () => {
  assert.equal(isLiveProvenanceRequiredForEnvironment('production'), true);
  assert.equal(isLiveProvenanceRequiredForEnvironment('PROD'), true);
  assert.equal(isLiveProvenanceRequiredForEnvironment('staging'), true);
  assert.equal(isLiveProvenanceRequiredForEnvironment('uat'), true);

  assert.equal(isLiveProvenanceRequiredForEnvironment('development'), false);
  assert.equal(isLiveProvenanceRequiredForEnvironment('dev'), false);
  assert.equal(isLiveProvenanceRequiredForEnvironment('test'), false);
  assert.equal(isLiveProvenanceRequiredForEnvironment('local'), false);
});

test('isSnapshotEligibleForEnvironment: enforces provenance policy', () => {
  // Live provenance is eligible everywhere
  assert.equal(isSnapshotEligibleForEnvironment('FLAGSMITH_LIVE', 'production').eligible, true);
  assert.equal(isSnapshotEligibleForEnvironment('FLAGSMITH_LIVE', 'staging').eligible, true);
  assert.equal(isSnapshotEligibleForEnvironment('FLAGSMITH_LIVE', 'development').eligible, true);

  // Synthetic provenance is blocked in production and staging
  const prodRes = isSnapshotEligibleForEnvironment('SYNTHETIC_FIXTURE', 'production');
  assert.equal(prodRes.eligible, false);
  assert.ok(prodRes.reason?.includes('Production and staging environments require verified live Flagsmith provenance'));

  const stagingRes = isSnapshotEligibleForEnvironment('SYNTHETIC_FIXTURE', 'staging');
  assert.equal(stagingRes.eligible, false);

  // Synthetic provenance is eligible in development/testing
  assert.equal(isSnapshotEligibleForEnvironment('SYNTHETIC_FIXTURE', 'development').eligible, true);
  assert.equal(isSnapshotEligibleForEnvironment('SYNTHETIC_FIXTURE', 'test').eligible, true);
});
