import test from 'node:test';
import assert from 'node:assert/strict';
import {
  formatTimeAgo,
  getSnapshotStatus,
  formatMaskedApiKey,
  getSnapshotTarget,
  filterSnapshotsForTarget,
} from './flagsmithHelpers.ts';
import type { FlagsmithIntegrationStatus, FlagsmithSnapshotSummary } from '../types/domain.ts';

test('formatTimeAgo: handles null, undefined, or empty timestamps safely', () => {
  assert.strictEqual(formatTimeAgo(null), 'Never');
  assert.strictEqual(formatTimeAgo(undefined), 'Never');
  assert.strictEqual(formatTimeAgo(''), 'Never');
  assert.strictEqual(formatTimeAgo('invalid-date'), 'Never');
});

test('formatTimeAgo: formats elapsed seconds, minutes, and hours accurately', () => {
  const fixedNow = new Date('2026-11-13T12:00:00Z');

  // 15 seconds ago
  const t15s = new Date('2026-11-13T11:59:45Z').toISOString();
  assert.strictEqual(formatTimeAgo(t15s, fixedNow), '15s ago');

  // 5 minutes ago
  const t5m = new Date('2026-11-13T11:55:00Z').toISOString();
  assert.strictEqual(formatTimeAgo(t5m, fixedNow), '5m ago');

  // 3 hours ago
  const t3h = new Date('2026-11-13T09:00:00Z').toISOString();
  assert.strictEqual(formatTimeAgo(t3h, fixedNow), '3h ago');

  // 1 day ago
  const t1d = new Date('2026-11-12T12:00:00Z').toISOString();
  assert.strictEqual(formatTimeAgo(t1d, fixedNow), '1 day ago');
});

test('getSnapshotStatus: reports SNAPSHOT UNAVAILABLE when unconfigured or snapshot missing', () => {
  const status: FlagsmithIntegrationStatus = {
    is_configured: false,
    status: 'UNCONFIGURED',
  };
  const res = getSnapshotStatus(status, null);
  assert.strictEqual(res.label, 'SNAPSHOT UNAVAILABLE');
  assert.strictEqual(res.isStale, false);
  assert.strictEqual(res.badgeStatus, 'UNCONFIGURED');
});

test('getSnapshotStatus: reports SNAPSHOT AVAILABLE when fresh snapshot exists within 24h', () => {
  const dummySnapshot: FlagsmithSnapshotSummary = {
    id: 1,
    fingerprint: 'abc123def456',
    features_count: 5,
    states_count: 5,
    segments_count: 2,
    is_trusted: true,
    created_at: '2026-11-13T10:00:00Z',
  };
  const status: FlagsmithIntegrationStatus = {
    is_configured: true,
    status: 'CONNECTED',
    is_snapshot_stale: false,
    snapshot_freshness_seconds: 120, // 2 minutes old
  };
  const res = getSnapshotStatus(status, dummySnapshot);
  assert.strictEqual(res.label, 'SNAPSHOT AVAILABLE');
  assert.strictEqual(res.isStale, false);
  assert.strictEqual(res.badgeStatus, 'CONNECTED');
});

test('getSnapshotStatus: reports SNAPSHOT STALE when snapshot freshness exceeds 24 hours', () => {
  const dummySnapshot: FlagsmithSnapshotSummary = {
    id: 1,
    fingerprint: 'abc123def456',
    features_count: 5,
    states_count: 5,
    segments_count: 2,
    is_trusted: true,
    created_at: '2026-11-13T10:00:00Z',
  };
  const status: FlagsmithIntegrationStatus = {
    is_configured: true,
    status: 'CONNECTED',
    is_snapshot_stale: true,
    snapshot_freshness_seconds: 90000,
  };
  const res = getSnapshotStatus(status, dummySnapshot);
  assert.strictEqual(res.label, 'SNAPSHOT STALE');
  assert.strictEqual(res.isStale, true);
  assert.strictEqual(res.badgeStatus, 'STALE');
});

test('formatMaskedApiKey: masks API key correctly preserving only last four digits', () => {
  assert.strictEqual(formatMaskedApiKey('abcd'), '••••••••••••••••••••abcd');
  assert.strictEqual(formatMaskedApiKey(null), '••••••••••••••••');
});

const liveSnapshot = {
  snapshot_id: 'snap-live',
  project_id: 53734,
  project_name: 'DEMO_PROJECT',
  environment_id: 115740,
  environment_name: 'Development',
  fingerprint: 'eadce8a5',
  completeness: 'COMPLETE',
  is_trusted: true,
  features_count: 3,
  feature_states_count: 3,
  segments_count: 0,
  feature_segments_count: 0,
  issues: [],
  retrieved_at: '2026-11-20T06:41:09Z',
  created_at: '2026-11-20T06:41:12Z',
} as FlagsmithSnapshotSummary;

const targetStatus = {
  is_configured: true,
  status: 'CONNECTED',
  selected_project_id: 53734,
  selected_project_name: 'DEMO_PROJECT',
  selected_environment_id: 115740,
  selected_environment_name: 'Development',
  is_snapshot_stale: false,
  snapshot_freshness_seconds: 30,
} as FlagsmithIntegrationStatus;

test('getSnapshotStatus: flags a snapshot captured from a different project', () => {
  const fixtureSnapshot = {
    ...liveSnapshot,
    project_id: 10,
    project_name: 'CheckoutPlatform',
    environment_id: 20,
    environment_name: 'production',
    provenance: 'SYNTHETIC_FIXTURE',
  } as FlagsmithSnapshotSummary;

  const res = getSnapshotStatus(targetStatus, fixtureSnapshot);
  assert.strictEqual(res.isTargetMismatch, true);
  assert.strictEqual(res.badgeStatus, 'WARNING');
  assert.strictEqual(res.label, 'SNAPSHOT TARGET MISMATCH');
  assert.match(res.mismatchDescription ?? '', /CheckoutPlatform \/ production/);
  assert.match(res.mismatchDescription ?? '', /DEMO_PROJECT \/ Development/);
});

test('getSnapshotStatus: flags a snapshot captured from a different environment in the same project', () => {
  const prodSnapshot = {
    ...liveSnapshot,
    environment_id: 115741,
    environment_name: 'Production',
  } as FlagsmithSnapshotSummary;

  const res = getSnapshotStatus(targetStatus, prodSnapshot);
  assert.strictEqual(res.isTargetMismatch, true);
  assert.match(res.mismatchDescription ?? '', /DEMO_PROJECT \/ Production/);
});

test('getSnapshotStatus: no mismatch when snapshot matches the saved target', () => {
  const res = getSnapshotStatus(targetStatus, liveSnapshot);
  assert.strictEqual(res.isTargetMismatch, false);
  assert.strictEqual(res.badgeStatus, 'CONNECTED');
  assert.strictEqual(res.label, 'SNAPSHOT AVAILABLE');
});

test('getSnapshotTarget: derives a label from the saved selection', () => {
  const target = getSnapshotTarget(targetStatus);
  assert.strictEqual(target.isKnown, true);
  assert.strictEqual(target.projectId, 53734);
  assert.strictEqual(target.environmentId, 115740);
  assert.strictEqual(target.label, 'DEMO_PROJECT / Development');
});

test('getSnapshotTarget: reports no target when the selection is incomplete', () => {
  assert.strictEqual(getSnapshotTarget(null).isKnown, false);
  assert.strictEqual(getSnapshotTarget({ is_configured: false, status: 'UNCONFIGURED' }).isKnown, false);
  assert.strictEqual(
    getSnapshotTarget({ ...targetStatus, selected_environment_id: null }).isKnown,
    false
  );
});

test('filterSnapshotsForTarget: never offers a snapshot from another project or environment', () => {
  const foreign = {
    ...liveSnapshot,
    snapshot_id: 'snap-prod-checkout',
    project_id: 10,
    project_name: 'CheckoutPlatform',
    environment_id: 20,
    environment_name: 'production',
  } as FlagsmithSnapshotSummary;

  const filtered = filterSnapshotsForTarget([foreign, liveSnapshot], targetStatus);
  assert.deepStrictEqual(
    filtered.map((s) => s.snapshot_id),
    ['snap-live']
  );

  assert.deepStrictEqual(filterSnapshotsForTarget([foreign], targetStatus), []);
  assert.strictEqual(filterSnapshotsForTarget([foreign], null).length, 1);
});

test('getSnapshotStatus: skips the mismatch check when no target is saved', () => {
  const res = getSnapshotStatus(
    { ...targetStatus, selected_project_id: null, selected_environment_id: null },
    liveSnapshot
  );
  assert.strictEqual(res.isTargetMismatch, false);
  assert.strictEqual(res.label, 'SNAPSHOT AVAILABLE');
});
