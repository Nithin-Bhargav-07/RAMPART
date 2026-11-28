import test from 'node:test';
import assert from 'node:assert/strict';
import {
  formatDuration,
  formatMetricValue,
  formatAllocation,
  canPerformOperatorAction,
  canAddInvestigationNote,
} from './commandCenterUtils.ts';

test('formatDuration: correctly formats seconds into sustained breach duration', () => {
  assert.equal(formatDuration(undefined), '—');
  assert.equal(formatDuration(null), '—');
  assert.equal(formatDuration(0), '0s sustained');
  assert.equal(formatDuration(45), '45s sustained');
  assert.equal(formatDuration(60), '1m sustained');
  assert.equal(formatDuration(125), '2m 5s sustained');
  assert.equal(formatDuration(3600), '60m sustained');
});

test('formatMetricValue: never converts missing or null values to 0', () => {
  assert.equal(formatMetricValue(undefined), '—');
  assert.equal(formatMetricValue(null), '—');
  assert.equal(formatMetricValue(0), '0');
  assert.equal(formatMetricValue(0.052), '0.0520');
  assert.equal(formatMetricValue(12.34567), '12.3457');
  assert.equal(formatMetricValue(100), '100');
});

test('formatAllocation: accurately distinguishes Boolean, Canary, and Multivariate without misleading totals', () => {
  const boolAlloc = formatAllocation('BOOLEAN');
  assert.equal(boolAlloc.label, 'Boolean Flag');
  assert.match(boolAlloc.sub || '', /Enabled \/ Disabled/);

  // The backend persists this type as BOOLEAN_TOGGLE.
  const boolToggleAlloc = formatAllocation('BOOLEAN_TOGGLE', 'control', []);
  assert.equal(boolToggleAlloc.label, 'Boolean Flag');
  assert.match(boolToggleAlloc.sub || '', /Enabled \/ Disabled/);

  const canaryAlloc = formatAllocation('CANARY', 'v1', ['v2']);
  assert.equal(canaryAlloc.label, 'Canary (1 treatment)');
  assert.equal(canaryAlloc.sub, 'Control: v1');

  const multiAlloc = formatAllocation('MULTIVARIATE', 'default', ['varA', 'varB']);
  assert.equal(multiAlloc.label, 'Multivariate (3 variants)');
  assert.equal(multiAlloc.sub, 'Base: default');
});

test('RBAC helpers: verify operator action and note permissions', () => {
  // Admin & Operator can perform operator actions (acknowledge, assign, resolve, dismiss, lifecycle)
  assert.equal(canPerformOperatorAction('ADMIN'), true);
  assert.equal(canPerformOperatorAction('OPERATOR'), true);
  assert.equal(canPerformOperatorAction('DEVELOPER'), false);
  assert.equal(canPerformOperatorAction(undefined), false);

  // All active roles can add investigation notes
  assert.equal(canAddInvestigationNote('ADMIN'), true);
  assert.equal(canAddInvestigationNote('OPERATOR'), true);
  assert.equal(canAddInvestigationNote('DEVELOPER'), true);
  assert.equal(canAddInvestigationNote(undefined), false);
});

