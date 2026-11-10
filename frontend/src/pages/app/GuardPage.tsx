import React, { useState } from 'react';
import {
  Activity,
  CheckCircle2,
  AlertTriangle,
  AlertOctagon,
  Clock,
  Play,
} from 'lucide-react';
import {
  PageHeader,
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
  Button,
  StatusBadge,
  Badge,
  Input,
} from '../../components/ui';

export const GuardPage: React.FC = () => {
  const [windowMinutes, setWindowMinutes] = useState('5');
  const [isEvaluating, setIsEvaluating] = useState(false);
  const [evaluationStatus, setEvaluationStatus] = useState<string | null>(null);

  const handleEvaluate = () => {
    setIsEvaluating(true);
    setTimeout(() => {
      setIsEvaluating(false);
      setEvaluationStatus('PROCEED');
    }, 700);
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Guard Telemetry Risk Engine"
        description="Continuous operational risk assessment. Ingests Prometheus metrics, prevents alert flapping via hysteresis, and computes evidence-backed decisions."
        breadcrumbs={[{ label: 'Console', href: '/app' }, { label: 'Guard' }]}
        badge={<Badge variant="blue">ACTIVE MONITORING</Badge>}
        actions={
          <Button
            variant="primary"
            size="sm"
            leftIcon={<Play className="h-4 w-4" />}
            onClick={handleEvaluate}
            isLoading={isEvaluating}
          >
            Trigger Guard Evaluation
          </Button>
        }
      />

      {/* Evaluation Outcomes Row */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        {/* Proceed Card */}
        <Card className="border-l-4 border-l-status-healthy">
          <CardHeader>
            <div className="flex items-center justify-between">
              <span className="text-xs font-mono font-bold uppercase tracking-wider text-emerald-700 dark:text-emerald-400">
                Decision Outcome
              </span>
              <StatusBadge status="PROCEED" size="sm" />
            </div>
            <CardTitle className="text-base mt-2 flex items-center gap-1.5">
              <CheckCircle2 className="h-4 w-4 text-emerald-500" /> PROCEED
            </CardTitle>
            <CardDescription>
              Telemetry metrics remain within strict nominal bounds across the evaluation window.
              Safe to advance to the next traffic canary stage.
            </CardDescription>
          </CardHeader>
        </Card>

        {/* Hold Card */}
        <Card className="border-l-4 border-l-status-warning">
          <CardHeader>
            <div className="flex items-center justify-between">
              <span className="text-xs font-mono font-bold uppercase tracking-wider text-amber-700 dark:text-amber-400">
                Decision Outcome
              </span>
              <StatusBadge status="HOLD" size="sm" />
            </div>
            <CardTitle className="text-base mt-2 flex items-center gap-1.5">
              <AlertTriangle className="h-4 w-4 text-amber-500" /> HOLD
            </CardTitle>
            <CardDescription>
              Telemetry exhibits borderline anomalies or insufficient traffic volume.
              Canary promotion is paused while traffic stabilizes.
            </CardDescription>
          </CardHeader>
        </Card>

        {/* Rollback Card */}
        <Card className="border-l-4 border-l-status-critical">
          <CardHeader>
            <div className="flex items-center justify-between">
              <span className="text-xs font-mono font-bold uppercase tracking-wider text-rose-700 dark:text-rose-400">
                Decision Outcome
              </span>
              <StatusBadge status="ROLLBACK" size="sm" />
            </div>
            <CardTitle className="text-base mt-2 flex items-center gap-1.5">
              <AlertOctagon className="h-4 w-4 text-rose-500" /> ROLLBACK
            </CardTitle>
            <CardDescription>
              Critical degradation threshold breached (e.g., error rate spike or p99 latency regression).
              Reverts traffic allocations to safe baseline.
            </CardDescription>
          </CardHeader>
        </Card>
      </div>

      {/* Guard Principles: Hysteresis & Cooldown */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base flex items-center gap-2">
            <Clock className="h-4 w-4 text-brand-blue" />
            Hysteresis Dampening & Cooldown Architecture
          </CardTitle>
          <CardDescription>
            Guard prevents metric flapping through dual thresholds and stateful evaluation dampening.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="p-4 rounded-lg bg-stone-50 dark:bg-brand-slate-shell/60 border border-stone-200/80 dark:border-brand-slate-border">
              <h4 className="text-xs font-bold uppercase tracking-wider font-mono text-stone-700 dark:text-stone-300 mb-1">
                Dual Threshold Gates
              </h4>
              <p className="text-xs text-stone-500 dark:text-stone-400 leading-relaxed">
                Separate warning and critical thresholds prevent premature rollbacks on minor transient spikes.
              </p>
            </div>

            <div className="p-4 rounded-lg bg-stone-50 dark:bg-brand-slate-shell/60 border border-stone-200/80 dark:border-brand-slate-border">
              <h4 className="text-xs font-bold uppercase tracking-wider font-mono text-stone-700 dark:text-stone-300 mb-1">
                Stateful Cooldown Timers
              </h4>
              <p className="text-xs text-stone-500 dark:text-stone-400 leading-relaxed">
                Mandates a minimum dwell time (e.g. 5 minutes) after any allocation change before promotion.
              </p>
            </div>

            <div className="p-4 rounded-lg bg-stone-50 dark:bg-brand-slate-shell/60 border border-stone-200/80 dark:border-brand-slate-border">
              <h4 className="text-xs font-bold uppercase tracking-wider font-mono text-stone-700 dark:text-stone-300 mb-1">
                Consecutive Window Recovery
              </h4>
              <p className="text-xs text-stone-500 dark:text-stone-400 leading-relaxed">
                Requires N consecutive healthy windows before recovering from a warning state.
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Manual Guard Run */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Operational Telemetry Evaluation</CardTitle>
          <CardDescription>
            Query Prometheus telemetry across a sliding time window to assess active rollout health.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex flex-col sm:flex-row gap-3 items-end">
            <div className="w-full sm:w-48">
              <Input
                label="Evaluation Window (Minutes)"
                type="number"
                value={windowMinutes}
                onChange={(e) => setWindowMinutes(e.target.value)}
                min="1"
                max="1440"
              />
            </div>
            <Button
              variant="primary"
              size="md"
              onClick={handleEvaluate}
              isLoading={isEvaluating}
              leftIcon={<Activity className="h-4 w-4" />}
            >
              Run Telemetry Assessment
            </Button>
          </div>

          {evaluationStatus && (
            <div className="mt-4 p-3 rounded-lg bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 flex items-center justify-between">
              <span className="text-xs font-semibold text-emerald-900 dark:text-emerald-200">
                Evaluation Window ({windowMinutes}m): Telemetry metrics healthy. Recommendation: PROCEED
              </span>
              <StatusBadge status="PROCEED" size="sm" />
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
};
