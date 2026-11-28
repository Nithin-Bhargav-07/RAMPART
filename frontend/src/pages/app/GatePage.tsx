import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { Play, RefreshCw, ShieldCheck } from 'lucide-react';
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
  LoadingState,
  PageHeader,
  Select,
} from '../../components/ui';
import { GateAssessmentCard } from '../../components/safety';
import { useAuth } from '../../context/AuthContext';
import * as rolloutApi from '../../api/rollouts';
import type { RolloutSummary } from '../../types/domain';
import type { GateAssessment } from '../../types/safety';
import {
  canEvaluateSafety,
  classifyApiError,
  type ClassifiedApiError,
} from '../../utils/safetyUtils';

function errorTitle(kind: ClassifiedApiError['kind']): string {
  switch (kind) {
    case 'forbidden':
      return 'Operator role required';
    case 'unauthorized':
      return 'Session expired';
    case 'unavailable':
      return 'Safety service unavailable';
    case 'network':
      return 'Backend unreachable';
    default:
      return 'Gate request failed';
  }
}

export const GatePage: React.FC = () => {
  const { user } = useAuth();
  const canEvaluate = canEvaluateSafety(user?.role);
  // Deep links from Command Center recommendations: /app/gate?rollout=<rollout_id>
  const [searchParams] = useSearchParams();
  const requestedRolloutId = searchParams.get('rollout') || '';

  const [rollouts, setRollouts] = useState<RolloutSummary[]>([]);
  const [rolloutsLoading, setRolloutsLoading] = useState(true);
  const [rolloutsError, setRolloutsError] = useState<ClassifiedApiError | null>(null);
  const [selectedRolloutId, setSelectedRolloutId] = useState('');

  const [assessment, setAssessment] = useState<GateAssessment | null>(null);
  const [assessmentLoading, setAssessmentLoading] = useState(false);
  const [assessmentError, setAssessmentError] = useState<ClassifiedApiError | null>(null);
  const [evaluating, setEvaluating] = useState(false);
  const [evaluationError, setEvaluationError] = useState<ClassifiedApiError | null>(null);
  const [strictReadiness, setStrictReadiness] = useState(false);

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
        if (requestedRolloutId && data.some((rollout) => rollout.rollout_id === requestedRolloutId)) {
          return requestedRolloutId;
        }
        return data[0]?.rollout_id || '';
      });
    } catch (err) {
      setRollouts([]);
      setRolloutsError(classifyApiError(err));
    } finally {
      setRolloutsLoading(false);
    }
  }, [requestedRolloutId]);

  useEffect(() => {
    loadRollouts();
  }, [loadRollouts]);

  const loadAssessment = useCallback(async (rolloutId: string) => {
    if (!rolloutId) {
      setAssessment(null);
      setAssessmentError(null);
      return;
    }
    setAssessmentLoading(true);
    setAssessmentError(null);
    try {
      const data = await rolloutApi.getLatestGateAssessment(rolloutId);
      setAssessment(data);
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

  const handleEvaluate = async () => {
    if (!selectedRolloutId || !canEvaluate) return;
    setEvaluating(true);
    setEvaluationError(null);
    try {
      const result = await rolloutApi.evaluateGate(selectedRolloutId, strictReadiness);
      setAssessment(result);
      setAssessmentError(null);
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
      leftIcon={<Play className="h-4 w-4" />}
      onClick={handleEvaluate}
      isLoading={evaluating}
      disabled={!canEvaluate || !selectedRolloutId}
      title={
        canEvaluate
          ? undefined
          : 'Operator or administrator role is required to run Gate evaluations.'
      }
    >
      Run Gate verification
    </Button>
  );

  return (
    <div className="space-y-6">
      <PageHeader
        title="Gate Pre-Rollout Validation"
        description="Deterministic pre-flight validation against a stored rollout configuration. Gate checks configuration validity, monitoring readiness, and simulated failure scenarios."
        breadcrumbs={[{ label: 'Console', href: '/app' }, { label: 'Gate' }]}
        badge={<Badge variant="accent">DETERMINISTIC</Badge>}
        actions={
          <Button
            variant="outline"
            size="sm"
            leftIcon={<RefreshCw className="h-3.5 w-3.5" />}
            onClick={() => {
              loadRollouts();
              if (selectedRolloutId) loadAssessment(selectedRolloutId);
            }}
            isLoading={rolloutsLoading || assessmentLoading}
          >
            Refresh
          </Button>
        }
      />

      {!canEvaluate && (
        <div className="rounded-lg border border-[#E1E5EB] dark:border-[#2B3241] bg-[#F9FAFB] dark:bg-[#12151D]/50 p-3 text-xs text-[#626C7A] dark:text-[#A1A5B5]">
          You are signed in as a{' '}
          <span className="font-mono font-semibold">{user?.role || 'UNKNOWN'}</span>.
          Gate evaluation is restricted to ADMIN and OPERATOR roles. The backend enforces
          this restriction; the disabled button is only a convenience.
        </div>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="text-base flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-[#1F1F1F] dark:text-[#ECECF4]" />
            Target rollout
          </CardTitle>
          <CardDescription>
            Gate evaluates a rollout that already exists in RAMPART. Select one to view its
            latest assessment.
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
              icon={<ShieldCheck className="h-6 w-6 text-[#1F1F1F] dark:text-[#ECECF4]" />}
              title="No rollouts available"
              description="Gate needs an existing rollout with a trusted configuration snapshot. Create a rollout first, then return here to validate it."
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
                    {rollout.feature_name} · {rollout.environment} ({rollout.rollout_id})
                  </option>
                ))}
              </Select>

              {canEvaluate && (
                <label className="flex items-center gap-2 text-xs text-[#626C7A] dark:text-[#A1A5B5]">
                  <input
                    type="checkbox"
                    checked={strictReadiness}
                    onChange={(event) => setStrictReadiness(event.target.checked)}
                    className="h-3.5 w-3.5 rounded border-[#E5E5E5] text-[#1F1F1F] focus:ring-[#1F1F1F] dark:border-[#2B3241] dark:bg-[#191E29]"
                  />
                  Strict readiness: block when telemetry readiness is UNVERIFIED
                </label>
              )}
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
                <LoadingState message="Loading latest Gate assessment..." />
              </CardContent>
            </Card>
          ) : assessmentError ? (
            <ErrorBanner
              title={errorTitle(assessmentError.kind)}
              message={assessmentError.message}
            />
          ) : (
            <GateAssessmentCard
              assessment={assessment}
              actions={evaluateButton}
              emptyDescription="No Gate assessment has been recorded for this rollout. Run Gate verification to evaluate the stored configuration."
            />
          )}
        </>
      )}
    </div>
  );
};
