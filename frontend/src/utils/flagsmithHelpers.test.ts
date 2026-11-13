import test from 'node:test';
import assert from 'node:assert/strict';
import { formatTimeAgo, getSnapshotStatus, formatMaskedApiKey } from './flagsmithHelpers.ts';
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
  assert.strictEqual(res.isAvailable, false);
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
  assert.strictEqual(res.isAvailable, true);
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
  assert.strictEqual(res.isAvailable, true);
  assert.strictEqual(res.isStale, true);
  assert.strictEqual(res.badgeStatus, 'STALE');
});

test('formatMaskedApiKey: masks API key correctly preserving only last four digits', () => {
  assert.strictEqual(formatMaskedApiKey('abcd'), '••••••••••••••••••••abcd');
  assert.strictEqual(formatMaskedApiKey(null), '••••••••••••••••');
});
