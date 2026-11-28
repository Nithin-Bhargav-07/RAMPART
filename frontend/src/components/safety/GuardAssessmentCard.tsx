import React from 'react';
import {
  Activity,
  AlertOctagon,
  AlertTriangle,
  Clock,
  Info,
  ShieldAlert,
} from 'lucide-react';
import {
  Badge,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  StatusBadge,
} from '../ui';
import { EvidenceQualityBadge } from './EvidenceBadge';
import { formatTimestamp } from '../../utils/safetyUtils';
import type { GuardAssessment, MetricEvaluation } from '../../types/safety';

export interface GuardAssessmentCardProps {
  assessment: GuardAssessment | null;
  title?: string;
  description?: string;
  /** Compact mode is used inside Rollout Detail and omits the metric table. */
  compact?: boolean;
  actions?: React.ReactNode;
  emptyDescription?: string;
  className?: string;
}

function formatMetricValue(
  metricName: string,
  value: number | null | undefined
): string {
  if (value === null || value === undefined || Number.isNaN(value)) return '—';
  const lower = metricName.toLowerCase();
  if (lower.includes('rate') || lower.includes('percent')) {
    const pct = value <= 1.0 ? value * 100 : value;
    return `${pct.toFixed(2)}%`;
  }
  if (lower.includes('latency') || lower.includes('duration') || lower.includes('time')) {
    return value < 1.0 ? `${Math.round(value * 1000)}ms` : `${value.toFixed(2)}s`;
  }
  return Number.isInteger(value) ? value.toString() : value.toFixed(3);
}

function formatRelativeDifference(
  metricName: string,
  value: number | null | undefined
): string {
  if (value === null || value === undefined || Number.isNaN(value)) return '—';
  const isRate = /rate|percent/i.test(metricName);
  const pct = isRate ? value * 100 : value;
  return `${pct > 0 ? '+' : ''}${pct.toFixed(1)}%`;
}

function MetricRow({ metric }: { metric: MetricEvaluation }) {
  const isRegression =
    metric.severity === 'CRITICAL' || metric.severity === 'AT_RISK';
  return (
    <tr className="hover:bg-[#F4F4F4] dark:hover:bg-[#202635]/50">
      <td className="px-3 py-2.5 font-semibold text-[#1F1F1F] dark:text-[#ECECF4]">
        {metric.metric_name}
      </td>
      <td className="px-3 py-2.5 text-[#777777] dark:text-[#A1A5B5]">
        {formatMetricValue(metric.metric_name, metric.control_value)}
      </td>
      <td className="px-3 py-2.5 font-medium text-[#1F1F1F] dark:text-[#ECECF4]">
        {formatMetricValue(metric.metric_name, metric.treatment_value)}
      </td>
      <td className="px-3 py-2.5">
        <span
          className={
            isRegression
              ? 'text-[#EF727C] font-semibold'
              : 'text-[#59B99A] font-semibold'
          }
        >
          {metric.absolute_difference === null
            ? '—'
            : `${metric.absolute_difference > 0 ? '+' : ''}${formatMetricValue(
                metric.metric_name,
                metric.absolute_difference
              )}`}
        </span>
      </td>
      <td className="px-3 py-2.5">
        <span
          className={
            isRegression
              ? 'text-[#EF727C] font-semibold'
              : 'text-[#59B99A] font-semibold'
          }
        >
          {formatRelativeDifference(metric.metric_name, metric.relative_difference)}
        </span>
      </td>
      <td className="px-3 py-2.5">
        <StatusBadge status={metric.severity} size="sm" />
      </td>
    </tr>
  );
}

export const GuardAssessmentCard: React.FC<GuardAssessmentCardProps> = ({
  assessment,
  title = 'Guard telemetry risk assessment',
  description = 'Evidence-backed operational risk assessment over a Prometheus evaluation window.',
  compact = false,
  actions,
  emptyDescription = 'No Guard assessment has been recorded for this rollout yet.',
  className,
}) => {
  if (!assessment) {
    return (
      <Card className={className}>
        <CardHeader>
          <div className="flex items-start justify-between gap-3">
            <div>
              <CardTitle className="text-sm flex items-center gap-2">
                <Activity className="h-4 w-4 text-[#0891B2] dark:text-[#55C6D8]" />
                {title}
              </CardTitle>
              <CardDescription>{description}</CardDescription>
            </div>
            <StatusBadge status="NOT_EVALUATED" size="sm" />
          </div>
        </CardHeader>
        <CardContent>
          <div className="rounded-lg border border-dashed border-[#E5E5E5] dark:border-[#2B3241] bg-[#F4F4F4] dark:bg-[#12151D]/50 p-4">
            <p className="text-xs text-[#777777] dark:text-[#A1A5B5]">{emptyDescription}</p>
            {actions && <div className="mt-3 flex flex-wrap gap-2">{actions}</div>}
          </div>
        </CardContent>
      </Card>
    );
  }

  const insufficient =
    assessment.status === 'INSUFFICIENT_EVIDENCE' ||
    assessment.evidence_quality === 'INSUFFICIENT';

  const sampleCounts = assessment.sample_counts || {};
  const reasons = assessment.reasons || [];
  const triggeredRules = assessment.triggered_rules || [];
  const metricEvaluations = assessment.metric_evaluations || [];

  return (
    <Card className={className}>
      <CardHeader>
        <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3">
          <div className="space-y-1">
            <CardTitle className="text-sm flex items-center gap-2">
              <Activity className="h-4 w-4 text-[#0891B2] dark:text-[#55C6D8]" />
              {title}
            </CardTitle>
            <CardDescription>{description}</CardDescription>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <StatusBadge status={assessment.status} size="sm" />
            <StatusBadge
              status={assessment.recommendation}
              size="sm"
              label={`REC: ${(assessment.recommendation || '').replace(/_/g, ' ')}`}
            />
            <EvidenceQualityBadge quality={assessment.evidence_quality} />
            {actions}
          </div>
        </div>
      </CardHeader>

      <CardContent className="space-y-4">
        {insufficient && (
          <div className="rounded-lg border border-[#F2D79E] dark:border-[#463923] bg-[#FCF7ED] dark:bg-[#282216] p-3">
            <p className="text-2xs font-semibold text-[#7D5715] dark:text-[#E6B45C] flex items-center gap-1.5">
              <ShieldAlert className="h-3.5 w-3.5" />
              Insufficient evidence
            </p>
            <p className="text-2xs text-[#7D5715] dark:text-[#E6B45C] mt-1">
              Guard could not establish a trustworthy production health verdict. Do not treat
              the recommendation as a success state.
            </p>
          </div>
        )}

        <div className="rounded-lg bg-[#F4F4F4] dark:bg-[#12151D]/50 border border-[#E5E5E5] dark:border-[#2B3241] p-3 space-y-2">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-x-4 gap-y-1 text-2xs font-mono text-[#777777] dark:text-[#A1A5B5]">
            <span>Evaluated: {formatTimestamp(assessment.evaluated_at)}</span>
            <span>Policy: {assessment.policy_version || '—'}</span>
            <span>Window start: {formatTimestamp(assessment.window_start)}</span>
            <span>Window end: {formatTimestamp(assessment.window_end)}</span>
            <span>
              Consecutive breaches: {assessment.consecutive_breaches ?? 0} · recoveries:{' '}
              {assessment.consecutive_recoveries ?? 0}
            </span>
            <span>
              Control: {assessment.control_variant || '—'} · Treatment:{' '}
              {assessment.treatment_variant || '—'}
            </span>
          </div>
          {assessment.is_duplicate_window && (
            <p className="text-2xs text-[#7D5715] dark:text-[#E6B45C] flex items-center gap-1.5">
              <Clock className="h-3 w-3" /> This evaluation reused an already-recorded
              window.
            </p>
          )}
          {Object.keys(sampleCounts).length > 0 && (
            <div className="flex flex-wrap gap-2 text-3xs font-mono text-[#777777] dark:text-[#A1A5B5]">
              {Object.entries(sampleCounts).map(([variant, count]) => (
                <span
                  key={variant}
                  className="px-1.5 py-0.5 rounded border border-[#E5E5E5] dark:border-[#2B3241]"
                >
                  {variant}: {count}
                </span>
              ))}
            </div>
          )}
        </div>

        {reasons.length > 0 && (
          <div className="space-y-1">
            <span className="text-2xs font-semibold text-[#1F1F1F] dark:text-[#ECECF4]">
              Assessment rationale
            </span>
            <ul className="space-y-1 text-2xs text-[#777777] dark:text-[#A1A5B5]">
              {reasons.map((reason, index) => (
                <li key={`${reason}-${index}`} className="flex items-start gap-1.5">
                  <Info className="h-3 w-3 mt-0.5 shrink-0" />
                  <span>{reason}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {triggeredRules.length > 0 && (
          <div className="rounded-lg border border-[#F4B6BA] dark:border-[#4E2228] bg-[#FDF1F2] dark:bg-[#2B171A] p-3 space-y-2">
            <span className="text-2xs font-semibold text-[#8B2127] dark:text-[#EF727C] flex items-center gap-1.5">
              <AlertOctagon className="h-3.5 w-3.5" /> Triggered policy rules
            </span>
            {triggeredRules.map((rule) => (
              <div
                key={`${rule.rule_id}-${rule.metric_name}`}
                className="text-2xs text-[#8B2127] dark:text-[#EF727C]"
              >
                <span className="font-mono font-semibold">{rule.rule_id}</span> ·{' '}
                {rule.metric_name} · observed {rule.observed_value} vs threshold{' '}
                {rule.threshold}
                <p className="text-3xs mt-0.5">{rule.message}</p>
              </div>
            ))}
          </div>
        )}

        {!compact && (
          <div className="space-y-2">
            <span className="text-2xs font-semibold text-[#1F1F1F] dark:text-[#ECECF4] flex items-center gap-1.5">
              <AlertTriangle className="h-3.5 w-3.5 text-[#E6B45C]" />
              Metric evaluations
            </span>
            {metricEvaluations.length === 0 ? (
              <p className="text-2xs text-[#999999] dark:text-[#777F90] italic">
                No metric evaluations were recorded in this assessment.
              </p>
            ) : (
              <div className="overflow-x-auto rounded-lg border border-[#E5E5E5] dark:border-[#2B3241]">
                <table className="w-full text-left text-2xs font-mono">
                  <thead className="bg-[#F4F4F4] dark:bg-[#202635] border-b border-[#E5E5E5] dark:border-[#2B3241] text-[#777777] dark:text-[#A1A5B5] text-3xs uppercase tracking-wider">
                    <tr>
                      <th className="px-3 py-2">Metric</th>
                      <th className="px-3 py-2">Control</th>
                      <th className="px-3 py-2">Treatment</th>
                      <th className="px-3 py-2">Abs. delta</th>
                      <th className="px-3 py-2">Rel. delta</th>
                      <th className="px-3 py-2">Severity</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E1E5EB] dark:divide-[#2B3241] bg-white dark:bg-[#191E29]">
                    {metricEvaluations.map((metric) => (
                      <MetricRow key={metric.metric_name} metric={metric} />
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {compact && metricEvaluations.length > 0 && (
          <div className="flex flex-wrap gap-1.5">
            {metricEvaluations.map((metric) => (
              <Badge
                key={metric.metric_name}
                variant="outline"
                size="sm"
                className="font-mono text-3xs"
              >
                {metric.metric_name}: {metric.severity}
              </Badge>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
};
