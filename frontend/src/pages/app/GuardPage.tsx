import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { Activity, RefreshCw, ServerCog } from 'lucide-react';
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  EmptyState,
  ErrorBanner,
  Input,
  LoadingState,
  PageHeader,
  Select,
} from '../../components/ui';
import { GuardAssessmentCard } from '../../components/safety';
import { useAuth } from '../../context/AuthContext';
import * as rolloutApi from '../../api/rollouts';
import * as healthApi from '../../api/health';
import type { RolloutSummary } from '../../types/domain';
import type { GuardAssessment, MonitoringWorkerStatus } from '../../types/safety';
import {
  canEvaluateSafety,
  classifyApiError,
  describeMonitoringWorker,
  formatTimestamp,
  type ClassifiedApiError,
} from '../../utils/safetyUtils';

function errorTitle(kind: ClassifiedApiError['kind']): string {
  switch (kind) {
    case 'forbidden':
      return 'Operator role required';
    case 'unauthorized':
      return 'Session expired';
    case 'unavailable':
      return 'Dependency unavailable';
    case 'network':
      return 'Backend unreachable';
    case 'conflict':
      return 'Evaluation window already recorded';
    case 'validation':
      return 'Invalid evaluation window';
    default:
      return 'Guard request failed';
  }
}

const WORKER_TONE_CLASSES: Record<string, string> = {
  healthy:
    'bg-[#EBF6F1] text-[#245942] border-[#B6DEC9] dark:bg-[#1B2B23] dark:text-[#7BCBB0] dark:border-[#2D4A3B]',
  warning:
    'bg-[#FCF7ED] text-[#7D5715] border-[#F2D79E] dark:bg-[#2C2417] dark:text-[#E6C078] dark:border-[#4D3E25]',
  critical:
    'bg-[#FDF1F2] text-[#8B2127] border-[#F4B6BA] dark:bg-[#2D1B1E] dark:text-[#F09B9F] dark:border-[#4F2B30]',
  info:
    'bg-[#F6F7ED] text-[#1F1F1F] border-[#E5E5E5] dark:bg-[#202635] dark:text-[#ECECF4] dark:border-[#2B3241]',
  neutral:
    'bg-[#F4F5F7] text-[#626C7A] border-[#E1E5EB] dark:bg-[#202635] dark:text-[#A1A5B5] dark:border-[#2B3241]',
};

export const GuardPage: React.FC = () => {
  const { user } = useAuth();
  const canEvaluate = canEvaluateSafety(user?.role);

  const [rollouts, setRollouts] = useState<RolloutSummary[]>([]);
  const [rolloutsLoading, setRolloutsLoading] = useState(true);
  const [rolloutsError, setRolloutsError] = useState<ClassifiedApiError | null>(null);
  const [selectedRolloutId, setSelectedRolloutId] = useState('');

  const [assessment, setAssessment] = useState<GuardAssessment | null>(null);
  const [assessmentLoading, setAssessmentLoading] = useState(false);
  const [assessmentError, setAssessmentError] = useState<ClassifiedApiError | null>(null);
  const [evaluating, setEvaluating] = useState(false);
  const [evaluationError, setEvaluationError] = useState<ClassifiedApiError | null>(null);
  const [windowMinutes, setWindowMinutes] = useState('5');
  const [windowError, setWindowError] = useState<string | null>(null);

  const [workerStatus, setWorkerStatus] = useState<MonitoringWorkerStatus | null>(null);
  const [workerLoading, setWorkerLoading] = useState(true);
  const [workerError, setWorkerError] = useState<ClassifiedApiError | null>(null);

  const loadWorkerStatus = useCallback(async () => {
    setWorkerLoading(true);
    setWorkerError(null);
    try {
      setWorkerStatus(await healthApi.getMonitoringWorkerStatus());
    } catch (err) {
      setWorkerStatus(null);
      setWorkerError(classifyApiError(err));
    } finally {
      setWorkerLoading(false);
    }
  }, []);

  const loadRollouts = useCallback(async () => {
    setRolloutsLoading(true);
    setRolloutsError(null);
    try {
      const data = await rolloutApi.listRollouts();
      setRollouts(data);
      setSelectedRolloutId((current) => {
        if (current && data.some((rollout) => rollout.rollout_id === current)) {
          return current;
        }
        return data[0]?.rollout_id || '';
      });
    } catch (err) {
      setRollouts([]);
      setRolloutsError(classifyApiError(err));
    } finally {
      setRolloutsLoading(false);
    }
  }, []);

  useEffect(() => {
    loadRollouts();
    loadWorkerStatus();
  }, [loadRollouts, loadWorkerStatus]);

  const loadAssessment = useCallback(async (rolloutId: string) => {
    if (!rolloutId) {
      setAssessment(null);
      setAssessmentError(null);
      return;
    }
    setAssessmentLoading(true);
    setAssessmentError(null);
    try {
      setAssessment(await rolloutApi.getLatestGuardAssessment(rolloutId));
    } catch (err) {
      const classified = classifyApiError(err);
      setAssessment(null);
      // 404 is the documented "no assessment yet" empty state.
      setAssessmentError(classified.kind === 'not_found' ? null : classified);
    } finally {
      setAssessmentLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAssessment(selectedRolloutId);
  }, [selectedRolloutId, loadAssessment]);

  const selectedRollout = useMemo(
    () => rollouts.find((rollout) => rollout.rollout_id === selectedRolloutId) || null,
    [rollouts, selectedRolloutId]
  );

  const workerDescription = useMemo(() => {
    const description = describeMonitoringWorker(workerStatus);
    if (workerError) {
      return {
        ...description,
        tone: 'neutral' as const,
        label: 'Worker status unavailable',
        description: workerError.message,
      };
    }
    return description;
  }, [workerStatus, workerError]);

  const handleEvaluate = async () => {
    if (!selectedRolloutId || !canEvaluate) return;
    const parsed = Number(windowMinutes);
    if (!Number.isFinite(parsed) || parsed < 1 || parsed > 1440) {
      setWindowError('Window must be a whole number between 1 and 1440 minutes.');
      return;
    }
    setWindowError(null);
    setEvaluating(true);
    setEvaluationError(null);
    try {
      const result = await rolloutApi.evaluateGuard(selectedRolloutId, parsed);
      setAssessment(result.assessment);
      setAssessmentError(null);
      loadWorkerStatus();
    } catch (err) {
      setEvaluationError(classifyApiError(err));
    } finally {
      setEvaluating(false);
    }
  };

  const evaluateButton = (
    <Button
      variant="primary"
      size="sm"
      leftIcon={<Activity className="h-4 w-4" />}
      onClick={handleEvaluate}
      isLoading={evaluating}
      disabled={!canEvaluate || !selectedRolloutId}
      title={
        canEvaluate
          ? undefined
          : 'Operator or administrator role is required to run Guard evaluations.'
      }
    >
      Run telemetry assessment
    </Button>
  );

  return (
    <div className="space-y-6">
      <PageHeader
        title="Guard Telemetry Risk Engine"
        description="Evidence-backed operational risk assessment over a Prometheus evaluation window. Guard recommends actions; it never mutates Flagsmith traffic automatically."
        breadcrumbs={[{ label: 'Console', href: '/app' }, { label: 'Guard' }]}
        badge={<Badge variant="blue">RISK ENGINE</Badge>}
        actions={
          <Button
            variant="outline"
            size="sm"
            leftIcon={<RefreshCw className="h-3.5 w-3.5" />}
            onClick={() => {
              loadRollouts();
              loadWorkerStatus();
              if (selectedRolloutId) loadAssessment(selectedRolloutId);
            }}
            isLoading={rolloutsLoading || assessmentLoading || workerLoading}
          >
            Refresh
          </Button>
        }
      />

      {!canEvaluate && (
        <div className="rounded-lg border border-[#E1E5EB] dark:border-[#2B3241] bg-[#F9FAFB] dark:bg-[#12151D]/50 p-3 text-xs text-[#626C7A] dark:text-[#A1A5B5]">
          You are signed in as a{' '}
          <span className="font-mono font-semibold">{user?.role || 'UNKNOWN'}</span>.
          Guard evaluation is restricted to ADMIN and OPERATOR roles. The backend enforces
          this restriction; the disabled button is only a convenience.
        </div>
      )}

      <Card>
        <CardHeader>
          <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-2">
            <div>
              <CardTitle className="text-base flex items-center gap-2">
                <ServerCog className="h-4 w-4 text-[#1F1F1F] dark:text-[#ECECF4]" />
                Continuous monitoring worker
              </CardTitle>
              <CardDescription>
                Background Guard evaluations are optional and disabled by default.
              </CardDescription>
            </div>
            <span
              className={`inline-flex items-center rounded-full border px-2.5 py-1 text-3xs font-mono uppercase tracking-wide ${WORKER_TONE_CLASSES[workerDescription.tone]}`}
            >
              {workerLoading ? 'LOADING' : workerDescription.label}
            </span>
          </div>
        </CardHeader>
        <CardContent className="space-y-2">
          <p className="text-xs text-[#626C7A] dark:text-[#A1A5B5]">
            {workerLoading ? 'Loading worker status...' : workerDescription.description}
          </p>
          {workerStatus && !workerError && (
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 text-2xs font-mono text-[#626C7A] dark:text-[#A1A5B5]">
              <span>
                Last cycle: {formatTimestamp(workerStatus.last_cycle_at)}
              </span>
              <span>
                Rollouts evaluated last cycle:{' '}
                {workerStatus.last_cycle_evaluated_rollouts}
              </span>
              <span>
                Poll interval: {workerStatus.poll_interval_seconds}s · window:{' '}
                {workerStatus.window_minutes}m
              </span>
            </div>
          )}
          {workerStatus?.last_error && (
            <div className="p-2.5 rounded-lg border border-[#F2D79E] dark:border-[#4D3E25] bg-[#FCF7ED] dark:bg-[#2C2417] text-2xs text-[#7D5715] dark:text-[#E6C078]">
              Last worker error: {workerStatus.last_error}
              {workerStatus.last_error_type
                ? ` (${workerStatus.last_error_type})`
                : ''}{' '}
              at {formatTimestamp(workerStatus.last_error_at)}
            </div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base flex items-center gap-2">
            <Activity className="h-4 w-4 text-[#0891B2] dark:text-[#55C6D8]" />
            Target rollout and evaluation window
          </CardTitle>
          <CardDescription>
            Guard reads Prometheus telemetry for this rollout and records the assessment in
            Chronicle.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {rolloutsLoading ? (
            <LoadingState message="Loading rollouts..." />
          ) : rolloutsError ? (
            <ErrorBanner
              title={errorTitle(rolloutsError.kind)}
              message={rolloutsError.message}
            />
          ) : rollouts.length === 0 ? (
            <EmptyState
              icon={<Activity className="h-6 w-6 text-[#0891B2] dark:text-[#55C6D8]" />}
              title="No rollouts available"
              description="Guard needs an existing rollout with Prometheus telemetry. Create a rollout and connect Prometheus first."
              action={
                <Link to="/app/rollouts">
                  <Button variant="primary" size="sm">
                    Go to Rollouts
                  </Button>
                </Link>
              }
            />
          ) : (
            <>
              <div className="grid grid-cols-1 sm:grid-cols-[1fr_180px] gap-3 items-start">
                <Select
                  label="Rollout"
                  value={selectedRolloutId}
                  onChange={(event) => setSelectedRolloutId(event.target.value)}
                  helperText={
                    selectedRollout
                      ? `${selectedRollout.feature_name} · ${selectedRollout.environment} · ${selectedRollout.rollout_id}`
                      : undefined
                  }
                >
                  {rollouts.map((rollout) => (
                    <option key={rollout.rollout_id} value={rollout.rollout_id}>
                      {rollout.feature_name} · {rollout.environment} (
                      {rollout.rollout_id})
                    </option>
                  ))}
                </Select>
                <Input
                  label="Window (minutes)"
                  type="number"
                  min="1"
                  max="1440"
                  value={windowMinutes}
                  onChange={(event) => {
                    setWindowMinutes(event.target.value);
                    setWindowError(null);
                  }}
                  error={windowError || undefined}
                />
              </div>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="text-2xs text-[#8992A0] dark:text-[#777F90]">
                  Evaluations require a configured Prometheus integration. Without it, the
                  backend returns an unavailable-dependency response.
                </p>
                {evaluateButton}
              </div>
            </>
          )}
        </CardContent>
      </Card>

      {evaluationError && (
        <ErrorBanner
          title={errorTitle(evaluationError.kind)}
          message={evaluationError.message}
          onDismiss={() => setEvaluationError(null)}
        />
      )}

      {selectedRolloutId && (
        <>
          {assessmentLoading ? (
            <Card>
              <CardContent>
                <LoadingState message="Loading latest Guard assessment..." />
              </CardContent>
            </Card>
          ) : assessmentError ? (
            <ErrorBanner
              title={errorTitle(assessmentError.kind)}
              message={assessmentError.message}
            />
          ) : (
            <GuardAssessmentCard
              assessment={assessment}
              actions={evaluateButton}
              emptyDescription="No Guard assessment has been recorded for this rollout. Run a telemetry assessment once Prometheus is configured."
            />
          )}
        </>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="text-sm">How Guard decisions are formed</CardTitle>
          <CardDescription>
            Statuses and recommendations shown above come from recorded assessments, never
            from this explanatory panel.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="p-3.5 rounded-lg bg-[#F9FAFB] dark:bg-[#12151D]/50 border border-[#E1E5EB] dark:border-[#2B3241]">
              <div className="flex items-center justify-between mb-1">
                <h4 className="text-xs font-bold uppercase tracking-wider font-mono text-[#626C7A] dark:text-[#A1A5B5]">
                  Evidence quality
                </h4>
                <code className="text-3xs font-mono text-[#626C7A] dark:text-[#A1A5B5]">
                  INSUFFICIENT_EVIDENCE
                </code>
              </div>
              <p className="text-2xs text-[#626C7A] dark:text-[#A1A5B5] leading-relaxed">
                Insufficient sample volume or stale telemetry produces an explicit
                INSUFFICIENT_EVIDENCE verdict, not a healthy one.
              </p>
            </div>
            <div className="p-3.5 rounded-lg bg-[#F9FAFB] dark:bg-[#12151D]/50 border border-[#E1E5EB] dark:border-[#2B3241]">
              <h4 className="text-xs font-bold uppercase tracking-wider font-mono text-[#626C7A] dark:text-[#A1A5B5] mb-1">
                Hysteresis
              </h4>
              <p className="text-2xs text-[#626C7A] dark:text-[#A1A5B5] leading-relaxed">
                Separate warning and critical thresholds plus consecutive-window tracking
                reduce alert flapping.
              </p>
            </div>
            <div className="p-3.5 rounded-lg bg-[#F9FAFB] dark:bg-[#12151D]/50 border border-[#E1E5EB] dark:border-[#2B3241]">
              <h4 className="text-xs font-bold uppercase tracking-wider font-mono text-[#626C7A] dark:text-[#A1A5B5] mb-1">
                Recommendations
              </h4>
              <p className="text-2xs text-[#626C7A] dark:text-[#A1A5B5] leading-relaxed">
                CONTINUE, INVESTIGATE, PAUSE_ROLLOUT and ROLLBACK_RECOMMENDED are advisory.
                Operators retain authoritative control.
              </p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};
