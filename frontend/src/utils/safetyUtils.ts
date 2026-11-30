/**
 * Pure presentation/classification helpers for Gate, Guard and Chronicle.
 *
 * Keeping these functions free of React and network state makes the important
 * safety semantics (insufficient evidence, unavailable dependencies, RBAC)
 * directly testable with the Node test runner.
 */

import type {
  ChronicleEvent,
  ChronicleIntegrityResult,
  GateAssessment,
  GuardAssessment,
  MonitoringWorkerStatus,
} from '../types/safety';

export type StatusTone = 'healthy' | 'warning' | 'critical' | 'neutral' | 'info';

export type ApiErrorKind =
  | 'unauthorized'
  | 'forbidden'
  | 'not_found'
  | 'conflict'
  | 'validation'
  | 'unavailable'
  | 'server'
  | 'network'
  | 'unknown';

export interface ClassifiedApiError {
  kind: ApiErrorKind;
  message: string;
}

interface ApiClientErrorLike {
  name: 'ApiClientError';
  message: string;
  status: number;
}

/**
 * Structural check avoids a runtime import from the API layer while still
 * recognising the client's typed error envelope.
 */
function isApiClientError(error: unknown): error is ApiClientErrorLike {
  if (typeof error !== 'object' || error === null) return false;
  const candidate = error as { name?: unknown; message?: unknown; status?: unknown };
  return (
    candidate.name === 'ApiClientError' &&
    typeof candidate.message === 'string' &&
    typeof candidate.status === 'number'
  );
}

/** Gate and Guard evaluation mutate persisted evidence, so only operators may run them. */
export function canEvaluateSafety(role?: string | null): boolean {
  return role === 'ADMIN' || role === 'OPERATOR';
}

/** Chronicle is read-only for every authenticated role, but not for anonymous users. */
export function canReadChronicle(role?: string | null): boolean {
  return role === 'ADMIN' || role === 'OPERATOR' || role === 'DEVELOPER' || role === 'DEMO';
}

function sanitizeMessage(message: string): string {
  const firstLine = message.split('\n')[0].trim();
  const withoutSecrets = firstLine
    .replace(/https?:\/\/\S+/gi, '[redacted-url]')
    .replace(/(bearer|api[_-]?key|token)\s*[:=]\s*\S+/gi, '$1=[redacted]');
  return withoutSecrets.length > 240
    ? `${withoutSecrets.slice(0, 237)}...`
    : withoutSecrets;
}

/**
 * Map transport failures to a small, meaningful UI vocabulary without ever
 * inventing a success state or leaking raw exception text.
 */
export function classifyApiError(error: unknown): ClassifiedApiError {
  if (isApiClientError(error)) {
    const message = sanitizeMessage(error.message || '');
    switch (error.status) {
      case 401:
        return {
          kind: 'unauthorized',
          message: message || 'Your session is no longer authenticated. Sign in again.',
        };
      case 403:
        return {
          kind: 'forbidden',
          message:
            message ||
            'You do not have permission to perform this action. Operator or administrator role is required.',
        };
      case 404:
        return {
          kind: 'not_found',
          message: message || 'The requested record was not found.',
        };
      case 409:
        return {
          kind: 'conflict',
          message: message || 'This evaluation window was already processed.',
        };
      case 422:
        return {
          kind: 'validation',
          message: message || 'The request was rejected because its parameters were invalid.',
        };
      case 424:
        return {
          kind: 'unavailable',
          message:
            message ||
            'A required dependency (Prometheus) is not configured or connected.',
        };
      case 503:
        return {
          kind: 'unavailable',
          message: message || 'The service is temporarily unavailable. Try again shortly.',
        };
      default:
        if (error.status >= 500) {
          return {
            kind: 'server',
            message:
              message || 'The server could not complete the request. Diagnostics were suppressed.',
          };
        }
        return {
          kind: 'unknown',
          message: message || 'The request failed.',
        };
    }
  }

  if (error instanceof TypeError) {
    return {
      kind: 'network',
      message: 'The RAMPART API could not be reached. Check that the backend is running.',
    };
  }

  return {
    kind: 'unknown',
    message: 'An unexpected client error occurred.',
  };
}

export function isForbidden(error: unknown): boolean {
  return isApiClientError(error) && error.status === 403;
}

export function isUnavailableDependency(error: unknown): boolean {
  return isApiClientError(error) && (error.status === 424 || error.status === 503);
}

export interface GateScenarioSummary {
  total: number;
  passed: number;
  failed: number;
  /** Gate scenario checks are deterministic simulations, never production telemetry. */
  simulated: true;
}

export function summarizeGateScenarios(
  assessment: GateAssessment | null | undefined
): GateScenarioSummary {
  const results = assessment?.scenario_results ?? [];
  const passed = results.filter((result) => result.passed).length;
  return {
    total: results.length,
    passed,
    failed: results.length - passed,
    simulated: true,
  };
}

export function isInsufficientEvidence(
  assessment: GuardAssessment | null | undefined
): boolean {
  if (!assessment) return false;
  return (
    assessment.status === 'INSUFFICIENT_EVIDENCE' ||
    assessment.evidence_quality === 'INSUFFICIENT'
  );
}

export interface MonitoringWorkerDescription {
  tone: StatusTone;
  label: string;
  description: string;
}

export function describeMonitoringWorker(
  status: MonitoringWorkerStatus | null | undefined
): MonitoringWorkerDescription {
  if (!status) {
    return {
      tone: 'neutral',
      label: 'Worker status unavailable',
      description: 'The monitoring worker status endpoint did not return a result.',
    };
  }

  switch (status.state) {
    case 'RUNNING':
      return {
        tone: 'healthy',
        label: 'Continuous monitoring running',
        description: `Evaluating active rollouts every ${status.poll_interval_seconds}s over a ${status.window_minutes}m window.`,
      };
    case 'STOPPED':
      return {
        tone: 'warning',
        label: 'Continuous monitoring stopped',
        description:
          'The worker is enabled but is not currently running. Automatic Guard evaluations are not being recorded.',
      };
    case 'DISABLED':
      return {
        tone: 'neutral',
        label: 'Continuous monitoring disabled',
        description:
          'The background Guard worker is disabled (MONITORING_WORKER_ENABLED=false). Run Guard evaluations manually.',
      };
    case 'UNAVAILABLE':
    default:
      return {
        tone: 'critical',
        label: 'Monitoring worker unavailable',
        description:
          'The worker is enabled but its lifecycle state could not be read from the application process.',
      };
  }
}

export function evidenceKindLabel(kind: string | null | undefined): string {
  switch (kind) {
    case 'PRODUCTION':
      return 'Production evidence';
    case 'SIMULATED':
      return 'Simulated evidence';
    case 'OPERATOR_RECORDED':
      return 'Operator recorded';
    case 'SYSTEM_GENERATED':
      return 'System generated';
    default:
      return kind ? kind.replace(/_/g, ' ').toLowerCase() : 'Unknown evidence';
  }
}

export function evidenceKindTone(kind: string | null | undefined): StatusTone {
  switch (kind) {
    case 'PRODUCTION':
      return 'healthy';
    case 'SIMULATED':
      return 'warning';
    case 'OPERATOR_RECORDED':
      return 'info';
    default:
      return 'neutral';
  }
}

export function humanizeEventType(eventType: string): string {
  return eventType
    .toLowerCase()
    .split('_')
    .map((word) => (word.length > 0 ? word[0].toUpperCase() + word.slice(1) : word))
    .join(' ');
}

export interface IntegritySummary {
  tone: StatusTone;
  headline: string;
  detail: string;
  checkedStreams: number;
  skippedStreams: number;
  eventCount: number;
  errorCount: number;
}

export function summarizeIntegrity(
  result: ChronicleIntegrityResult | null | undefined
): IntegritySummary {
  if (!result) {
    return {
      tone: 'neutral',
      headline: 'Integrity not yet verified',
      detail: 'Run verification to check the hash chain for one or all streams.',
      checkedStreams: 0,
      skippedStreams: 0,
      eventCount: 0,
      errorCount: 0,
    };
  }

  const checkedStreams = result.streams_checked.length;
  const skippedStreams = result.streams_skipped.length;
  const errorCount = result.errors.length;
  const streamWord = checkedStreams === 1 ? 'stream' : 'streams';
  const skippedSuffix =
    skippedStreams > 0
      ? ` ${skippedStreams} stream${skippedStreams === 1 ? '' : 's'} were not checked.`
      : '';

  if (result.is_valid) {
    return {
      tone: 'healthy',
      headline: `Hash chain valid across ${checkedStreams} ${streamWord}`,
      detail: `${result.event_count} event${result.event_count === 1 ? '' : 's'} verified.${skippedSuffix}`,
      checkedStreams,
      skippedStreams,
      eventCount: result.event_count,
      errorCount,
    };
  }

  return {
    tone: 'critical',
    headline: `Hash chain verification failed`,
    detail: `${errorCount} error${errorCount === 1 ? '' : 's'} found across ${checkedStreams} ${streamWord}.${skippedSuffix}`,
    checkedStreams,
    skippedStreams,
    eventCount: result.event_count,
    errorCount,
  };
}

export function describeChronicleEvent(event: ChronicleEvent): string {
  const target = event.rollout_id
    ? `rollout ${event.rollout_id}`
    : event.feature_name
    ? `feature ${event.feature_name}`
    : event.stream_key;
  return `${humanizeEventType(event.event_type)} on ${target}.`;
}

export function formatCount(value: number | null | undefined): string {
  return typeof value === 'number' ? value.toLocaleString() : '—';
}

export function formatTimestamp(value: string | null | undefined): string {
  if (!value) return '—';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return '—';
  return date.toLocaleString();
}

export function formatMetricVal(name: string, val: number | null | undefined): string {
  if (val === null || val === undefined || Number.isNaN(val)) return '—';
  const lower = name.toLowerCase();
  if (lower.includes('rate') || lower.includes('error') || lower.includes('percent')) {
    const pct = val <= 1.0 ? val * 100 : val;
    return `${pct.toFixed(2)}%`;
  }
  if (lower.includes('latency') || lower.includes('duration') || lower.includes('time')) {
    if (val < 1.0) {
      return `${Math.round(val * 1000)}ms`;
    }
    return `${val.toFixed(2)}s`;
  }
  return Number.isInteger(val) ? val.toString() : val.toFixed(3);
}

export function getRelativeDiff(
  ctrl: number | null | undefined,
  trt: number | null | undefined
): { formatted: string; isRegression: boolean } {
  if (ctrl === null || ctrl === undefined || trt === null || trt === undefined) {
    return { formatted: '—', isRegression: false };
  }
  if (ctrl === 0) {
    return { formatted: 'N/A (base 0)', isRegression: trt > 0 };
  }
  const diffPct = ((trt - ctrl) / Math.abs(ctrl)) * 100;
  const sign = diffPct > 0 ? '+' : '';
  return {
    formatted: `${sign}${diffPct.toFixed(1)}%`,
    isRegression: diffPct > 0,
  };
}

