import test from 'node:test';
import assert from 'node:assert/strict';
import {
  canEvaluateSafety,
  canReadChronicle,
  classifyApiError,
  describeMonitoringWorker,
  evidenceKindLabel,
  evidenceKindTone,
  formatTimestamp,
  humanizeEventType,
  formatMetricVal,
  getRelativeDiff,
  isForbidden,
  isInsufficientEvidence,
  isUnavailableDependency,
  summarizeGateScenarios,
  summarizeIntegrity,
} from './safetyUtils.ts';
import type {
  GateAssessment,
  GuardAssessment,
  MonitoringWorkerStatus,
} from '../types/safety.ts';

function apiError(status: number, message: string): Error {
  const error = new Error(message) as Error & { status: number };
  error.name = 'ApiClientError';
  error.status = status;
  return error;
}

function gateFixture(
  scenarioResults: GateAssessment['scenario_results']
): GateAssessment {
  return {
    assessment_id: 'gate-1',
    feature_name: 'checkout',
    experiment_id: 'exp-1',
    environment: 'production',
    config_fingerprint: 'abc',
    evaluated_at: '2026-11-19T10:00:00Z',
    status: 'READY',
    overall_status: 'READY',
    can_proceed: true,
    config_validation: { is_valid: true, errors: [], warnings: [] },
    monitoring_readiness: {
      overall_status: 'AVAILABLE',
      metrics: [],
      missing_metrics: [],
      warnings: [],
    },
    scenario_results: scenarioResults,
    warnings: [],
    blocking_reasons: [],
    guard_policy_version: 'v1',
    explanation: 'ok',
  };
}

function guardFixture(
  overrides: Partial<GuardAssessment> = {}
): GuardAssessment {
  return {
    assessment_id: 'guard-1',
    feature_name: 'checkout',
    experiment_id: 'exp-1',
    control_variant: 'control',
    treatment_variant: 'treatment',
    evaluated_at: '2026-11-19T10:00:00Z',
    window_start: '2026-11-19T09:55:00Z',
    window_end: '2026-11-19T10:00:00Z',
    status: 'HEALTHY',
    overall_status: 'HEALTHY',
    evidence_quality: 'SUFFICIENT',
    recommendation: 'CONTINUE',
    metric_evaluations: [],
    triggered_rules: [],
    reasons: [],
    policy_version: 'v1',
    sample_counts: {},
    consecutive_breaches: 0,
    consecutive_recoveries: 0,
    is_duplicate_window: false,
    ...overrides,
  };
}

function workerFixture(
  state: MonitoringWorkerStatus['state']
): MonitoringWorkerStatus {
  return {
    state,
    enabled: state !== 'DISABLED',
    is_running: state === 'RUNNING',
    poll_interval_seconds: 60,
    window_minutes: 5,
    started_at: null,
    last_cycle_at: null,
    last_cycle_evaluated_rollouts: 0,
    last_error: null,
    last_error_type: null,
    last_error_at: null,
  };
}

test('RBAC helpers match backend role requirements', () => {
  assert.equal(canEvaluateSafety('ADMIN'), true);
  assert.equal(canEvaluateSafety('OPERATOR'), true);
  assert.equal(canEvaluateSafety('DEVELOPER'), false);
  assert.equal(canEvaluateSafety('DEMO'), false);
  assert.equal(canEvaluateSafety(undefined), false);

  assert.equal(canReadChronicle('ADMIN'), true);
  assert.equal(canReadChronicle('OPERATOR'), true);
  assert.equal(canReadChronicle('DEVELOPER'), true);
  assert.equal(canReadChronicle('DEMO'), true);
  assert.equal(canReadChronicle(undefined), false);
});

test('classifyApiError maps dependency and authorization failures distinctly', () => {
  assert.equal(classifyApiError(apiError(403, 'Forbidden')).kind, 'forbidden');
  assert.equal(
    classifyApiError(apiError(424, 'Prometheus is not configured.')).kind,
    'unavailable'
  );
  assert.equal(classifyApiError(apiError(503, 'Chronicle down')).kind, 'unavailable');
  assert.equal(classifyApiError(apiError(404, 'Missing')).kind, 'not_found');
  assert.equal(classifyApiError(apiError(409, 'Duplicate')).kind, 'conflict');
  assert.equal(classifyApiError(apiError(422, 'Bad window')).kind, 'validation');
  assert.equal(classifyApiError(apiError(500, 'Boom')).kind, 'server');
  assert.equal(classifyApiError(new TypeError('fetch failed')).kind, 'network');
  assert.equal(classifyApiError(new Error('unexpected')).kind, 'unknown');
});

test('classifyApiError sanitizes URLs, tokens and multi-line diagnostics', () => {
  const classified = classifyApiError(
    apiError(500, 'Request to https://internal.example/api failed\nTraceback: secret')
  );
  assert.equal(classified.kind, 'server');
  assert.ok(!classified.message.includes('internal.example'));
  assert.ok(!classified.message.includes('Traceback'));
  assert.ok(classified.message.includes('[redacted-url]'));
});

test('forbidden and unavailable dependency helpers are structural', () => {
  assert.equal(isForbidden(apiError(403, 'nope')), true);
  assert.equal(isForbidden(apiError(500, 'nope')), false);
  assert.equal(isUnavailableDependency(apiError(424, 'nope')), true);
  assert.equal(isUnavailableDependency(apiError(503, 'nope')), true);
  assert.equal(isUnavailableDependency(apiError(422, 'nope')), false);
});

test('summarizeGateScenarios counts real scenario results and labels them simulated', () => {
  const summary = summarizeGateScenarios(
    gateFixture([
      {
        scenario_id: 'NORMAL_ROLLOUT',
        description: 'normal',
        simulated_characteristics: {},
        expected_guard_status: 'HEALTHY',
        actual_guard_status: 'HEALTHY',
        passed: true,
        explanation: 'ok',
      },
      {
        scenario_id: 'STALE_METRICS',
        description: 'stale',
        simulated_characteristics: {},
        expected_guard_status: 'INSUFFICIENT_EVIDENCE',
        actual_guard_status: 'HEALTHY',
        passed: false,
        explanation: 'mismatch',
      },
    ])
  );
  assert.deepEqual(summary, { total: 2, passed: 1, failed: 1, simulated: true });
  assert.deepEqual(summarizeGateScenarios(null), {
    total: 0,
    passed: 0,
    failed: 0,
    simulated: true,
  });
});

test('isInsufficientEvidence honours status and evidence quality', () => {
  assert.equal(isInsufficientEvidence(null), false);
  assert.equal(isInsufficientEvidence(guardFixture()), false);
  assert.equal(
    isInsufficientEvidence(guardFixture({ status: 'INSUFFICIENT_EVIDENCE' })),
    true
  );
  assert.equal(
    isInsufficientEvidence(guardFixture({ evidence_quality: 'INSUFFICIENT' })),
    true
  );
});

test('describeMonitoringWorker distinguishes running, stopped, disabled and unavailable', () => {
  assert.equal(describeMonitoringWorker(workerFixture('RUNNING')).tone, 'healthy');
  assert.equal(describeMonitoringWorker(workerFixture('STOPPED')).tone, 'warning');
  assert.equal(describeMonitoringWorker(workerFixture('DISABLED')).tone, 'neutral');
  assert.equal(
    describeMonitoringWorker(workerFixture('UNAVAILABLE')).tone,
    'critical'
  );
  assert.equal(describeMonitoringWorker(null).tone, 'neutral');
  assert.match(
    describeMonitoringWorker(workerFixture('RUNNING')).description,
    /60s/
  );
});

test('summarizeIntegrity never claims verification before it ran', () => {
  const pending = summarizeIntegrity(null);
  assert.equal(pending.tone, 'neutral');
  assert.match(pending.headline, /not yet verified/i);
  assert.equal(pending.checkedStreams, 0);

  const valid = summarizeIntegrity({
    is_valid: true,
    checked_at: '2026-11-19T10:00:00Z',
    event_count: 12,
    streams_checked: [
      {
        stream_key: 'prod:checkout',
        is_valid: true,
        event_count: 12,
        checked_at: '2026-11-19T10:00:00Z',
        errors: [],
      },
    ],
    streams_skipped: [],
    errors: [],
  });
  assert.equal(valid.tone, 'healthy');
  assert.equal(valid.eventCount, 12);
  assert.match(valid.detail, /12 events verified/);

  const invalid = summarizeIntegrity({
    is_valid: false,
    checked_at: '2026-11-19T10:00:00Z',
    event_count: 12,
    streams_checked: [
      {
        stream_key: 'prod:checkout',
        is_valid: false,
        event_count: 12,
        checked_at: '2026-11-19T10:00:00Z',
        errors: ['hash mismatch'],
      },
    ],
    streams_skipped: ['prod:other'],
    errors: ['prod:checkout: hash mismatch'],
  });
  assert.equal(invalid.tone, 'critical');
  assert.equal(invalid.skippedStreams, 1);
  assert.equal(invalid.errorCount, 1);
  assert.match(invalid.detail, /not checked/);
});

test('evidence labels and tones keep simulated evidence distinct from production', () => {
  assert.equal(evidenceKindLabel('PRODUCTION'), 'Production evidence');
  assert.equal(evidenceKindTone('PRODUCTION'), 'healthy');
  assert.equal(evidenceKindTone('SIMULATED'), 'warning');
  assert.equal(evidenceKindTone('SYSTEM_GENERATED'), 'neutral');
  assert.equal(evidenceKindLabel('CUSTOM_KIND'), 'custom kind');
});

test('humanizeEventType and formatTimestamp handle unknown values honestly', () => {
  assert.equal(humanizeEventType('GATE_ASSESSMENT_BLOCKED'), 'Gate Assessment Blocked');
  assert.equal(formatTimestamp(null), '—');
  assert.equal(formatTimestamp('not-a-date'), '—');
});

test('formatMetricVal and getRelativeDiff calculate percentages and format metrics accurately', () => {
  assert.equal(formatMetricVal('http_error_rate', 0.05), '5.00%');
  assert.equal(formatMetricVal('latency_p95', 0.25), '250ms');
  assert.equal(formatMetricVal('latency_p95', 1.5), '1.50s');
  assert.equal(formatMetricVal('request_count', 1200), '1200');
  assert.equal(formatMetricVal('unknown', null), '—');

  const diffNominal = getRelativeDiff(100, 105);
  assert.equal(diffNominal.formatted, '+5.0%');
  assert.equal(diffNominal.isRegression, true);

  const diffZero = getRelativeDiff(0, 5);
  assert.equal(diffZero.formatted, 'N/A (base 0)');
  assert.equal(diffZero.isRegression, true);

  const diffNull = getRelativeDiff(null, 5);
  assert.equal(diffNull.formatted, '—');
  assert.equal(diffNull.isRegression, false);
});

